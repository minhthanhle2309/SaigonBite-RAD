"""Application operations for UC13 and UC16."""

from datetime import date, timedelta
from pathlib import Path
import re
import sqlite3


class RequestError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def connect(path, mode):
    uri = Path(path).resolve().as_uri()
    db = sqlite3.connect(f"{uri}?mode={mode}", uri=True)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def validate_hub(form):
    code = form.get("code", "").strip().upper()
    name = form.get("name", "").strip()
    capacity = form.get("capacity", "").strip()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{0,23}", code):
        raise RequestError("Use 1–24 letters, digits or hyphens for the hub code.")
    if not 1 <= len(name) <= 80:
        raise RequestError("Enter a hub name of 1–80 characters.")
    if not re.fullmatch(r"[0-9]{1,9}", capacity) or int(capacity) < 1:
        raise RequestError("Enter a positive whole number for capacity (up to 9 digits).")
    return code, name, int(capacity)


class HubRepository:
    def __init__(self, db):
        self.db = db

    def list_hubs(self):
        return self.db.execute("SELECT * FROM hubs ORDER BY archived, code").fetchall()

    def get(self, hub_id):
        row = self.db.execute("SELECT * FROM hubs WHERE id = ?", (hub_id,)).fetchone()
        if row is None:
            raise RequestError("Hub not found. Refresh the hub list.", 404)
        return row

    def create(self, form):
        try:
            with self.db:
                result = self.db.execute(
                    "INSERT INTO hubs (code, name, capacity) VALUES (?, ?, ?) RETURNING *",
                    validate_hub(form),
                ).fetchone()
        except sqlite3.IntegrityError as exc:
            if exc.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise RequestError("This hub code is already in use.", 409) from exc
            raise
        return result

    def update(self, hub_id, form, *, archive=False):
        version = form.get("version", "")
        if not re.fullmatch(r"[1-9][0-9]{0,17}", version):
            raise RequestError("Missing or invalid version. Refresh the hub details.")
        if archive:
            changes, values = "archived = 1", ()
        else:
            changes, values = "code = ?, name = ?, capacity = ?", validate_hub(form)
        try:
            with self.db:
                result = self.db.execute(
                    f"UPDATE hubs SET {changes}, version = version + 1 "
                    "WHERE id = ? AND version = ? AND archived = 0 RETURNING *",
                    (*values, hub_id, int(version)),
                ).fetchone()
                if result is None:
                    self.get(hub_id)
                    raise RequestError("Hub changed or was archived. Refresh before continuing.", 409)
        except sqlite3.IntegrityError as exc:
            if exc.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise RequestError("This hub code is already in use.", 409) from exc
            raise
        return result


REPORTS = {
    "sales": ("Sales", "Sum of order totals for orders placed in the period whose current status is delivered. VND. This is not a payment reconciliation."),
    "workload": ("Hub workload", "Count of orders placed per hub in the period, including rejected and cancelled orders. This is an intake count, not live kitchen load."),
    "delivery": ("Delivery performance", "Deliveries completed in the period, broken down by outcome. Average minutes from pickup to completion uses successful deliveries only."),
}


def allowed_hubs(db, permitted):
    rows = db.execute("SELECT id, code, name FROM hubs ORDER BY code").fetchall()
    return [row for row in rows if permitted is None or row["id"] in permitted]


def produce_report(db, params, permitted):
    kind = params.get("type", "")
    if kind not in REPORTS:
        raise RequestError("Choose a supported report type.")
    try:
        start, end = (date.fromisoformat(params.get(key, "")) for key in ("start", "end"))
        if any(params.get(key) != value.isoformat() for key, value in (("start", start), ("end", end))):
            raise ValueError
        stop = end + timedelta(days=1)
    except (ValueError, OverflowError) as exc:
        raise RequestError("Enter valid start and end dates (YYYY-MM-DD).") from exc
    if end < start:
        raise RequestError("The end date cannot precede the start date.")
    scope = params.get("scope", "")
    hubs = allowed_hubs(db, permitted)
    by_id = {str(row["id"]): row for row in hubs}
    if scope == "all":
        label = "All permitted hubs"
    elif scope in by_id:
        label = f"{by_id[scope]['code']} · {by_id[scope]['name']}"
        hubs = [by_id[scope]]
    elif re.fullmatch(r"[1-9][0-9]{0,17}", scope):
        raise RequestError("This hub scope is unavailable to your account.", 403)
    else:
        raise RequestError("Choose a valid hub scope.")
    rows = []
    status = "No data"
    hub_ids = [row["id"] for row in hubs]
    if hub_ids:
        placeholders = ",".join("?" for _ in hub_ids)
        bounds = (f"{start} 00:00:00", f"{stop} 00:00:00", *hub_ids)
        if kind == "delivery":
            result = db.execute(
                "SELECT COUNT(*) AS n, SUM(d.outcome = 'delivered') AS delivered, "
                "SUM(d.outcome = 'failed') AS failed, "
                "ROUND(AVG(CASE WHEN d.outcome = 'delivered' THEN "
                "(julianday(d.completed_at) - julianday(d.picked_up_at)) * 1440 END), 1) AS minutes "
                "FROM deliveries d JOIN orders o ON o.id = d.order_id "
                f"WHERE d.completed_at >= ? AND d.completed_at < ? AND o.hub_id IN ({placeholders})",
                bounds,
            ).fetchone()
            if result["n"]:
                status = "Complete"
                rows = [("Completed delivery attempts", result["n"]), ("Delivered", result["delivered"]),
                        ("Failed", result["failed"]), ("Average successful delivery time (min)",
                         result["minutes"] if result["minutes"] is not None else "Undefined")]
        elif kind == "sales":
            result = db.execute(
                "SELECT COUNT(*) AS n, COUNT(total_due_vnd) AS priced, SUM(total_due_vnd) AS total "
                "FROM orders WHERE placed_at >= ? AND placed_at < ? AND status = 'delivered' "
                f"AND hub_id IN ({placeholders})", bounds,
            ).fetchone()
            if result["n"]:
                complete = result["n"] == result["priced"]
                status = "Complete" if complete else "Incomplete — missing order totals"
                rows = [("Delivered orders", result["n"]),
                        ("Sales total (VND)", result["total"] if complete else "Unavailable")]
        else:
            rows = db.execute(
                "SELECT h.code || ' · ' || h.name, COUNT(*) FROM orders o "
                "JOIN hubs h ON h.id = o.hub_id WHERE o.placed_at >= ? AND o.placed_at < ? "
                f"AND h.id IN ({placeholders}) GROUP BY h.id ORDER BY h.code", bounds,
            ).fetchall()
            if rows:
                status = "Complete"
    return {"kind": kind, "title": REPORTS[kind][0], "basis": REPORTS[kind][1],
            "start": start.isoformat(), "end": end.isoformat(), "scope": label,
            "rows": rows, "status": status}
