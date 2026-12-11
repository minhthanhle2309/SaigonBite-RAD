"""UC03, UC04, UC07 and UC10 demonstration on the shared order tables."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import re
import secrets
import time

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from model import RequestError, connect


VN = timezone(timedelta(hours=7))
KITCHEN_HUBS = {"kitchen-d1": 1, "kitchen-d7": 2}
DEMO_SHIPPERS = {1: "shipper-d1", 2: "shipper-d7"}


def now():
    return datetime.now(VN).strftime("%Y-%m-%d %H:%M:%S")


def write_milestone(db, order_id, version, state, timestamp, reason=None):
    db.execute(
        "INSERT INTO order_milestones VALUES (?, ?, ?, ?, ?)",
        (order_id, version, state, timestamp, reason),
    )


def quote_order(db, menu_key, quantity, address):
    if not re.fullmatch(r"[1-9][0-9]{0,7}:[A-Z]+", menu_key):
        raise RequestError("Select a valid hub and menu item.")
    if not re.fullmatch(r"[1-9][0-9]?", quantity) or int(quantity) > 20:
        raise RequestError("Enter a quantity between 1 and 20.")
    address = address.strip()
    if not 4 <= len(address) <= 120:
        raise RequestError("Enter a fictional delivery address of 4–120 characters.")
    hub_id, code = menu_key.split(":")
    item = db.execute(
        "SELECT m.*, h.name, h.capacity FROM demo_menu m JOIN hubs h ON h.id = m.hub_id "
        "WHERE h.id = ? AND m.item_code = ? AND h.archived = 0", (int(hub_id), code),
    ).fetchone()
    if item is None:
        raise RequestError("This hub or menu item is unavailable. Select another item.", 409)
    active = db.execute(
        "SELECT COUNT(*) FROM orders WHERE hub_id = ? "
        "AND status IN ('pending', 'confirmed', 'preparing', 'ready')", (int(hub_id),),
    ).fetchone()[0]
    if active >= item["capacity"]:
        raise RequestError("Hub capacity is full. Choose another hub or try again later.", 409)
    return {"menu": menu_key, "hub_id": int(hub_id), "hub_name": item["name"], "item_code": code,
            "item_name": item["item_name"], "price": item["unit_price_vnd"], "quantity": int(quantity),
            "address": address, "total": item["unit_price_vnd"] * int(quantity)}


def place_order(db, customer, key, quote):
    with db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            "SELECT order_id FROM order_details WHERE customer = ? AND client_request_id = ?", (customer, key),
        ).fetchone()
        if existing:
            return existing[0]
        if not quote or quote["key"] != key or time.time() > quote["expires"]:
            raise RequestError("The quote expired or changed. Request a new quote.", 409)
        current = quote_order(db, quote["menu"], str(quote["quantity"]), quote["address"])
        if any(quote[field] != value for field, value in current.items()):
            raise RequestError("The quote changed. Request and review a fresh quote.", 409)
        timestamp = now()
        order_id = db.execute(
            "INSERT INTO orders (hub_id, placed_at, status, total_due_vnd) VALUES (?, ?, 'pending', ?)",
            (current["hub_id"], timestamp, current["total"]),
        ).lastrowid
        db.execute(
            "INSERT INTO order_details (order_id, customer, client_request_id, item_code, item_name, "
            "unit_price_vnd, quantity, address, payment_method) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'COD')",
            (order_id, customer, key, current["item_code"], current["item_name"], current["price"],
             current["quantity"], current["address"]),
        )
        write_milestone(db, order_id, 1, "pending", timestamp)
        return order_id


def scoped_orders(db, scope_field, scope, order_id=None):
    # Callers select the scope from this fixed allowlist.
    column = {"customer": "d.customer", "hub": "o.hub_id", "shipper": "d.shipper"}[scope_field]
    dataset = (
        "SELECT o.id, o.hub_id, o.status, o.total_due_vnd, d.version, d.item_name, d.quantity, "
        "d.address, d.payment_method, d.pickup_at, d.cash_collected_vnd "
        "FROM orders o JOIN order_details d ON d.order_id = o.id "
        f"WHERE {column} = ?"
    )
    if order_id is None:
        return db.execute(dataset + " ORDER BY o.id DESC", (scope,)).fetchall()
    row = db.execute(dataset + " AND o.id = ?", (scope, order_id)).fetchone()
    if not row:
        raise RequestError("This order is unavailable to your account.", 404)
    return row


def apply_transition(db, actor, group, order_id, form):
    actions = {
        "kitchen": {"confirm": ("pending", "confirmed"), "reject": ("pending", "rejected"),
                    "ready": ("confirmed", "ready")},
        "shipper": {"pickup": ("ready", "out_for_delivery"),
                    "deliver": ("out_for_delivery", "delivered"), "fail": ("out_for_delivery", "failed")},
    }
    action = form.get("action")
    if action not in actions[group]:
        raise RequestError("Choose an available workflow action.")
    source, target = actions[group][action]
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = scoped_orders(db, "hub", KITCHEN_HUBS[actor], order_id) if group == "kitchen" else (
            scoped_orders(db, "shipper", actor, order_id)
        )
        if str(row["version"]) != form.get("version") or row["status"] != source:
            raise RequestError("The order changed. Reload before continuing.", 409)
        reason = form.get("reason", "").strip() if action in {"reject", "fail"} else None
        if reason is not None and not 1 <= len(reason) <= 120:
            raise RequestError("Enter a reason of 1–120 characters.")
        cash = None
        if action == "deliver":
            raw = form.get("cash", "")
            if not re.fullmatch(r"[0-9]{1,12}", raw) or int(raw) != row["total_due_vnd"]:
                raise RequestError("COD received must match the order total.")
            cash = int(raw)
        timestamp = now()
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (target, order_id))
        db.execute("UPDATE order_details SET version = version + 1 WHERE order_id = ?", (order_id,))
        if action == "ready":
            db.execute("UPDATE order_details SET shipper = ? WHERE order_id = ?",
                       (DEMO_SHIPPERS[row["hub_id"]], order_id))
        if action == "pickup":
            db.execute("UPDATE order_details SET pickup_at = ? WHERE order_id = ?", (timestamp, order_id))
        if action in {"deliver", "fail"}:
            db.execute("INSERT INTO deliveries VALUES (?, ?, ?, ?)", (order_id, row["pickup_at"], timestamp, target))
            db.execute("UPDATE order_details SET cash_collected_vnd = ? WHERE order_id = ?", (cash, order_id))
        write_milestone(db, order_id, row["version"] + 1, target, timestamp, reason)
    return target


def register_workflow(app, require_role):
    bp = Blueprint("workflow", __name__)

    def database(mode):
        return closing(connect(current_app.config["DATABASE"], mode))

    @bp.get("/orders")
    @require_role("Customer")
    def orders():
        with database("ro") as db:
            menu = db.execute("SELECT m.*, h.name FROM demo_menu m JOIN hubs h ON h.id = m.hub_id "
                              "WHERE h.archived = 0 ORDER BY m.hub_id, m.item_code").fetchall()
            items = scoped_orders(db, "customer", session["user"])
        return render_template("page.html", page="orders", menu=menu, items=items, quote=session.get("quote"))

    @bp.post("/orders/quote")
    @require_role("Customer")
    def quote():
        with database("ro") as db:
            db.execute("BEGIN")
            result = quote_order(db, request.form.get("menu", ""), request.form.get("quantity", ""),
                                 request.form.get("address", ""))
        session["quote"] = {**result, "key": secrets.token_urlsafe(24), "expires": time.time() + 600}
        return redirect(url_for("workflow.orders"), code=303)

    @bp.post("/orders")
    @require_role("Customer")
    def confirm():
        key = request.form.get("key", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{32}", key):
            raise RequestError("The confirmation key is invalid.")
        with database("rw") as db:
            order_id = place_order(db, session["user"], key, session.get("quote"))
        session.pop("quote", None)
        return redirect(url_for("workflow.track", order_id=order_id), code=303)

    @bp.get("/orders/<int:order_id>")
    @require_role("Customer")
    def track(order_id):
        with database("ro") as db:
            db.execute("BEGIN")
            order = scoped_orders(db, "customer", session["user"], order_id)
            history = db.execute("SELECT state, occurred_at FROM order_milestones "
                                 "WHERE order_id = ? ORDER BY version", (order_id,)).fetchall()
        return render_template("page.html", page="track", order=order, history=history, fetched_at=now())

    @bp.get("/kitchen")
    @require_role("Kitchen")
    def kitchen():
        with database("ro") as db:
            items = scoped_orders(db, "hub", KITCHEN_HUBS[session["user"]])
        return render_template("page.html", page="kitchen", items=items)

    @bp.post("/kitchen/<int:order_id>")
    @require_role("Kitchen")
    def kitchen_action(order_id):
        with database("rw") as db:
            target = apply_transition(db, session["user"], "kitchen", order_id, request.form)
        flash(f"Order {order_id}: {target.replace('_', ' ')}.")
        return redirect(url_for("workflow.kitchen"), code=303)

    @bp.get("/delivery")
    @require_role("Shipper")
    def delivery():
        with database("ro") as db:
            items = scoped_orders(db, "shipper", session["user"])
        return render_template("page.html", page="delivery", items=items)

    @bp.post("/delivery/<int:order_id>")
    @require_role("Shipper")
    def delivery_action(order_id):
        with database("rw") as db:
            target = apply_transition(db, session["user"], "shipper", order_id, request.form)
        flash(f"Order {order_id}: {target.replace('_', ' ')}.")
        return redirect(url_for("workflow.delivery"), code=303)

    app.register_blueprint(bp)
