"""Local SaigonBite RAD prototype, Team F4 (Võ Tấn Tài, 524H0126)."""

from contextlib import closing
from functools import wraps
from hmac import compare_digest
from pathlib import Path
import secrets
import sqlite3

import click
from flask import Flask, flash, redirect, render_template, request, session, url_for

from model import REPORTS, HubRepository, RequestError, allowed_hubs, connect, produce_report
from workflow import register_workflow


ROOT = Path(__file__).resolve().parent
ACCOUNTS = {
    "admin": ("demo-admin", "Admin", None),
    "manager": ("demo-manager", "Manager", None),
    "manager-d1": ("demo-d1", "Manager", frozenset({1})),
    "customer": ("demo-customer", "Customer", None),
    "customer-2": ("demo-customer2", "Customer", None),
    "kitchen-d1": ("demo-kitchen", "Kitchen", None),
    "kitchen-d7": ("demo-kitchen7", "Kitchen", None),
    "shipper-d1": ("demo-shipper", "Shipper", None),
    "shipper-d7": ("demo-shipper7", "Shipper", None),
}
WORKSPACES = {"Admin": "hubs", "Manager": "reports", "Customer": "workflow.orders",
              "Kitchen": "workflow.kitchen", "Shipper": "workflow.delivery"}


def initialize(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    schema = (ROOT / "schema.sql").read_text(encoding="utf-8")
    seed = (ROOT / "seed-demo.sql").read_text(encoding="utf-8")
    extension = (ROOT / "workflow.sql").read_text(encoding="utf-8")
    path.touch(exist_ok=False)
    try:
        with closing(connect(path, "rw")) as db:
            db.executescript(f"BEGIN;\n{schema}\n{seed}\n{extension}\nCOMMIT;")
    except Exception:
        path.unlink()
        raise


def create_app(database=None):
    app = Flask(__name__)
    app.config.update(DATABASE=database or ROOT / "instance" / "demo.sqlite3",
                      SECRET_KEY=secrets.token_bytes(32), SESSION_COOKIE_SAMESITE="Strict",
                      MAX_CONTENT_LENGTH=16_384, TRUSTED_HOSTS=["127.0.0.1", "localhost"])

    @app.cli.command("init-demo")
    def init_demo():
        """Create a fresh local database with synthetic demonstration data."""
        try:
            initialize(app.config["DATABASE"])
        except FileExistsError as exc:
            raise click.ClickException("Demo database already exists. Existing data was preserved.") from exc
        click.echo(f"Created {app.config['DATABASE']}")

    @app.cli.command("upgrade-demo")
    def upgrade_demo():
        """Preserve the original prototype database and add the workflow tables."""
        try:
            with closing(connect(app.config["DATABASE"], "rw")) as db:
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version == 2:
                    click.echo("Demo database already supports the workflow.")
                    return
                if version != 0:
                    raise click.ClickException(f"Unsupported demo database version {version}.")
                extension = (ROOT / "workflow.sql").read_text(encoding="utf-8")
                db.executescript(f"BEGIN IMMEDIATE;\n{extension}\nCOMMIT;")
        except sqlite3.Error as exc:
            raise click.ClickException(f"Database upgrade failed: {exc}") from exc
        click.echo("Workflow tables installed. Existing records preserved.")

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            expected = session.get("csrf")
            if not expected or not compare_digest(expected.encode(), request.form.get("csrf", "").encode()):
                # The session token is URL-safe ASCII.
                raise RequestError("This form has expired. Reload the page and try again.")

    @app.context_processor
    def page_context():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe()
        name = session.get("user")
        account = ACCOUNTS.get(name)
        role = account[1] if account else None
        return {"csrf": session["csrf"], "role": role, "username": name,
                "workspace": url_for(WORKSPACES.get(role, "index")), "accounts": ACCOUNTS}

    @app.errorhandler(RequestError)
    def request_error(exc):
        return render_template("page.html", page="error", error=str(exc)), exc.status

    @app.errorhandler(sqlite3.Error)
    def database_error(exc):
        app.logger.error("SQLite operation failed", exc_info=exc)
        return render_template("page.html", page="error", error=
                               "Database unavailable. Check local setup and refresh before retrying."), 503

    def require_role(role):
        def decorate(view):
            @wraps(view)
            def secured(*args, **kwargs):
                account = ACCOUNTS.get(session.get("user"))
                if not account or account[1] != role:
                    raise RequestError(f"Sign in as {role} to access this operation.", 403)
                return view(*args, **kwargs)
            return secured
        return decorate

    @app.get("/")
    def index():
        return render_template("page.html", page="home")

    @app.post("/login")
    def login():
        name = request.form.get("username", "")
        account = ACCOUNTS.get(name)
        if not account or not compare_digest(account[0].encode(), request.form.get("password", "").encode()):
            raise RequestError("Invalid demo account or password.", 401)
        session.clear()
        session["user"] = name
        return redirect(url_for(WORKSPACES[account[1]]), code=303)

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"), code=303)

    @app.get("/hubs")
    @require_role("Admin")
    def hubs():
        with closing(connect(app.config["DATABASE"], "ro")) as db:
            return render_template("page.html", page="hubs", hubs=HubRepository(db).list_hubs())

    @app.post("/hubs")
    @require_role("Admin")
    def create_hub():
        with closing(connect(app.config["DATABASE"], "rw")) as db:
            row = HubRepository(db).create(request.form)
        flash("Hub created.")
        return redirect(url_for("hub", hub_id=row["id"]), code=303)

    @app.get("/hubs/<int:hub_id>")
    @require_role("Admin")
    def hub(hub_id):
        with closing(connect(app.config["DATABASE"], "ro")) as db:
            return render_template("page.html", page="hub", hub=HubRepository(db).get(hub_id))

    @app.post("/hubs/<int:hub_id>")
    @app.post("/hubs/<int:hub_id>/archive", defaults={"archive": True})
    @require_role("Admin")
    def change_hub(hub_id, archive=False):
        with closing(connect(app.config["DATABASE"], "rw")) as db:
            HubRepository(db).update(hub_id, request.form, archive=archive)
        flash("Hub archived. Historical records were retained." if archive else "Hub updated.")
        return redirect(url_for("hub", hub_id=hub_id), code=303)

    @app.get("/reports")
    @require_role("Manager")
    def reports():
        permitted = ACCOUNTS[session["user"]][2]
        with closing(connect(app.config["DATABASE"], "ro")) as db:
            db.execute("BEGIN")
            options = allowed_hubs(db, permitted)
            response = produce_report(db, request.args, permitted) if request.args else None
        return render_template("page.html", page="reports", report_types=REPORTS,
                               hubs=options, report=response)

    register_workflow(app, require_role)
    return app
