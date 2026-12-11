"""End-to-end HTTP and SQLite postcondition tests using disposable databases."""

from contextlib import closing
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import create_app, initialize
from model import connect


class PrototypeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db_path = Path(temp.name) / "test.sqlite3"
        initialize(self.db_path)
        self.app = create_app(self.db_path)
        self.client = self.app.test_client()

    def csrf(self):
        with self.client.session_transaction() as session:
            return session["csrf"]

    def sign_in(self, name, password):
        self.client.get("/")
        response = self.post("/login", username=name, password=password, follow=True)
        self.assertEqual(response.status_code, 200)
        return response

    def post(self, path, follow=False, **fields):
        return self.client.post(path, data={**fields, "csrf": self.csrf()}, follow_redirects=follow)

    def report(self, kind="sales", start="2026-12-10", end="2026-12-11", scope="all"):
        return self.client.get("/reports", query_string=dict(type=kind, start=start, end=end, scope=scope))

    def snapshot(self):
        with closing(connect(self.db_path, "ro")) as db:
            return tuple(db.iterdump())

    def test_uc13_create_read_update_persist_and_reject_stale_version(self):
        self.sign_in("admin", "demo-admin")
        created = self.post("/hubs", code="d3", name="District 3", capacity="15", follow=True)
        self.assertEqual(created.status_code, 200)
        self.assertIn(b"Hub created.", created.data)
        with closing(connect(self.db_path, "ro")) as db:
            found = db.execute("SELECT id, capacity, version FROM hubs WHERE code = 'D3'").fetchone()
        self.assertEqual(tuple(found)[1:], (15, 1))
        path = f"/hubs/{found['id']}"
        before_read = self.snapshot()
        self.assertIn(b"District 3", self.client.get(path).data)
        self.assertEqual(self.snapshot(), before_read)
        updated = self.post(path, code="D3", name="District 3 Annex", capacity="18", version="1", follow=True)
        self.assertIn(b"Hub updated.", updated.data)
        with closing(connect(self.db_path, "ro")) as db:
            row = db.execute("SELECT name, capacity, version FROM hubs WHERE id = ?", (found["id"],)).fetchone()
        self.assertEqual(tuple(row), ("District 3 Annex", 18, 2))
        before_stale = self.snapshot()
        stale = self.post(path, code="D3", name="Wrong", capacity="3", version="1")
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(self.snapshot(), before_stale)

    def test_uc13_invalid_duplicate_missing_and_csrf_leave_database_unchanged(self):
        self.sign_in("admin", "demo-admin")
        before = self.snapshot()
        self.assertEqual(self.post("/hubs", code="D3", name="D3", capacity="0").status_code, 400)
        self.assertEqual(self.post("/hubs", code="d1", name="Duplicate", capacity="3").status_code, 409)
        self.assertEqual(self.client.get("/hubs/999").status_code, 404)
        self.assertEqual(self.post("/hubs/999", code="D3", name="D3", capacity="3", version="1").status_code, 404)
        self.assertEqual(self.client.post("/hubs", data={"code": "D3"}).status_code, 400)
        self.assertEqual(self.snapshot(), before)

    def test_uc13_archive_preserves_orders_deliveries_and_blocks_edits(self):
        self.sign_in("admin", "demo-admin")
        self.assertIn(b"/hubs/1/archive", self.client.get("/hubs/1").data)
        archived = self.post("/hubs/1/archive", version="1", follow=True)
        self.assertIn(b"Historical records were retained.", archived.data)
        with closing(connect(self.db_path, "ro")) as db:
            self.assertEqual(tuple(db.execute("SELECT archived, version FROM hubs WHERE id = 1").fetchone()), (1, 2))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM orders WHERE hub_id = 1").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM deliveries WHERE order_id = 101").fetchone()[0], 1)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        before = self.snapshot()
        self.assertEqual(self.post("/hubs/1", code="D1", name="Archived edit", capacity="3", version="2").status_code, 409)
        self.assertEqual(self.snapshot(), before)
        self.post("/logout")
        self.sign_in("manager-d1", "demo-d1")
        self.assertIn(b"<td>120000</td>", self.report(scope="1").data)

    def test_role_checks_prevent_disclosure_and_mutation(self):
        before = self.snapshot()
        self.assertEqual(self.client.get("/hubs/1").status_code, 403)
        self.assertEqual(self.client.get("/reports").status_code, 403)
        self.sign_in("manager", "demo-manager")
        denied = self.client.get("/hubs/1")
        self.assertEqual(denied.status_code, 403)
        self.assertNotIn(b"District 1 Kitchen", denied.data)
        self.assertEqual(self.post("/hubs", code="D3", name="D3", capacity="3").status_code, 403)
        self.assertEqual(self.post("/hubs/1", code="D1", name="Edit", capacity="5", version="1").status_code, 403)
        self.assertEqual(self.post("/hubs/1/archive", version="1").status_code, 403)
        self.post("/logout")
        self.sign_in("admin", "demo-admin")
        self.assertEqual(self.report().status_code, 403)
        self.assertEqual(self.snapshot(), before)

    def test_uc16_calculates_all_three_reports_without_writing(self):
        self.sign_in("manager", "demo-manager")
        before = self.snapshot()
        sales = self.report()
        self.assertEqual(sales.status_code, 200)
        self.assertIn(b"<th scope=\"row\">Sales total (VND)</th><td>215000</td>", sales.data)
        workload = self.report("workload")
        self.assertEqual(workload.status_code, 200)
        self.assertIn("D1 · District 1 Kitchen</th><td>2</td>".encode(), workload.data)
        self.assertIn("D7 · District 7 Kitchen</th><td>3</td>".encode(), workload.data)
        delivery = self.report("delivery")
        self.assertEqual(delivery.status_code, 200)
        for label, value in [("Completed delivery attempts", "3"), ("Delivered", "2"), ("Failed", "1"),
                             ("Average successful delivery time (min)", "22.5")]:
            self.assertIn(f">{label}</th><td>{value}</td>".encode(), delivery.data)
        self.assertEqual(self.snapshot(), before)

    def test_uc16_scope_period_invalid_and_empty_results(self):
        self.sign_in("manager-d1", "demo-d1")
        before = self.snapshot()
        self.assertIn(b"<td>120000</td>", self.report().data)
        self.assertIn(b"<td>120000</td>", self.report(end="2026-12-10", scope="1").data)
        denied = self.report(scope="2")
        self.assertEqual(denied.status_code, 403)
        self.assertNotIn(b"District 7", denied.data)
        self.assertEqual(self.report(start="2026-02-30").status_code, 400)
        self.assertEqual(self.report(start="2026-12-11", end="2026-12-10").status_code, 400)
        self.assertEqual(self.report(kind="unknown").status_code, 400)
        empty = self.report(start="2026-12-11")
        self.assertEqual(empty.status_code, 200)
        self.assertIn(b"No eligible records", empty.data)
        self.assertNotIn(b"Sales total (VND)", empty.data)
        self.assertEqual(self.snapshot(), before)

    def test_uc16_missing_total_is_incomplete_and_source_failure_is_unavailable(self):
        self.sign_in("manager", "demo-manager")
        with closing(connect(self.db_path, "rw")) as db, db:
            db.execute("UPDATE orders SET total_due_vnd = NULL WHERE id = 101")
        before = self.snapshot()
        incomplete = self.report()
        self.assertEqual(incomplete.status_code, 200)
        self.assertIn(b"Incomplete", incomplete.data)
        self.assertIn(b"<td>Unavailable</td>", incomplete.data)
        self.assertNotIn(b"<td>95000</td>", incomplete.data)
        self.assertEqual(self.snapshot(), before)
        self.app.config["DATABASE"] = self.db_path.with_name("absent.sqlite3")
        with self.assertLogs(self.app.logger, level="ERROR"):
            failed = self.report()
        self.assertEqual(failed.status_code, 503)
        self.assertIn(b"Database unavailable", failed.data)
        self.assertEqual(self.snapshot(), before)

    def test_init_refuses_existing_database(self):
        before = self.snapshot()
        with self.assertRaises(FileExistsError):
            initialize(self.db_path)
        self.assertEqual(self.snapshot(), before)

    def quote_order(self):
        response = self.post("/orders/quote", menu="1:RICE", quantity="2", address="12 Demo Street", follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"130000 VND", response.data)
        with self.client.session_transaction() as session:
            return session["quote"]["key"]

    def create_order(self):
        key = self.quote_order()
        response = self.post("/orders", key=key)
        self.assertEqual(response.status_code, 303)
        return int(response.location.rsplit("/", 1)[-1]), key

    def switch_role(self, name, password):
        self.post("/logout")
        self.sign_in(name, password)

    def test_uc03_replay_price_snapshot_and_stale_quote(self):
        self.sign_in("customer", "demo-customer")
        order_id, key = self.create_order()
        before = self.snapshot()
        self.assertEqual(self.post("/orders", key=key).location, f"/orders/{order_id}")
        self.assertEqual(self.snapshot(), before)
        with closing(connect(self.db_path, "ro")) as db:
            order = db.execute("SELECT status, total_due_vnd FROM orders WHERE id = ?", (order_id,)).fetchone()
            detail = db.execute("SELECT quantity, unit_price_vnd, address FROM order_details WHERE order_id = ?",
                                (order_id,)).fetchone()
            self.assertEqual(tuple(order), ("pending", 130000))
            self.assertEqual(tuple(detail), (2, 65000, "12 Demo Street"))
        stale_key = self.quote_order()
        with closing(connect(self.db_path, "rw")) as db, db:
            db.execute("UPDATE demo_menu SET unit_price_vnd = 70000 WHERE item_code = 'RICE' AND hub_id = 1")
        before = self.snapshot()
        self.assertEqual(self.post("/orders", key=stale_key).status_code, 409)
        self.assertEqual(self.snapshot(), before)

    def test_uc03_confirmation_rechecks_hub_capacity(self):
        self.sign_in("customer", "demo-customer")
        self.create_order()
        with closing(connect(self.db_path, "rw")) as db, db:
            db.execute("UPDATE hubs SET capacity = 1 WHERE id = 1")
        self.assertEqual(self.post("/orders/quote", menu="1:RICE", quantity="2",
                                   address="12 Demo Street").status_code, 409)
        with closing(connect(self.db_path, "rw")) as db, db:
            db.execute("UPDATE hubs SET capacity = 20 WHERE id = 1")
        key = self.quote_order()
        with closing(connect(self.db_path, "rw")) as db, db:
            db.execute("UPDATE hubs SET capacity = 1 WHERE id = 1")
        before = self.snapshot()
        self.assertEqual(self.post("/orders", key=key).status_code, 409)
        self.assertEqual(self.snapshot(), before)

    def test_uc04_tracking_is_private_and_read_only(self):
        self.sign_in("customer", "demo-customer")
        order_id, _ = self.create_order()
        path = f"/orders/{order_id}"
        before = self.snapshot()
        owned = self.client.get(path)
        self.assertEqual(owned.status_code, 200)
        self.assertIn(b"Pending", owned.data)
        self.assertIn(b"Recorded milestones", owned.data)
        self.assertNotIn(b"12 Demo Street", owned.data)
        self.switch_role("customer-2", "demo-customer2")
        foreign, absent = self.client.get(path), self.client.get("/orders/99999")
        self.assertEqual((foreign.status_code, absent.status_code), (404, 404))
        self.assertNotIn(b"130000", foreign.data)
        self.assertEqual(self.snapshot(), before)

    def test_uc07_reject_requires_reason_and_correct_hub(self):
        self.sign_in("customer", "demo-customer")
        order_id, _ = self.create_order()
        path = f"/kitchen/{order_id}"
        self.switch_role("kitchen-d7", "demo-kitchen7")
        before = self.snapshot()
        self.assertEqual(self.post(path, action="confirm", version="1").status_code, 404)
        self.switch_role("kitchen-d1", "demo-kitchen")
        self.assertEqual(self.post(path, action="reject", version="1").status_code, 400)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.post(path, action="reject", version="1", reason="Item unavailable").status_code, 303)
        with closing(connect(self.db_path, "ro")) as db:
            row = db.execute("SELECT state, reason FROM order_milestones WHERE order_id = ? AND version = 2",
                             (order_id,)).fetchone()
            self.assertEqual(tuple(row), ("rejected", "Item unavailable"))
        before = self.snapshot()
        self.assertEqual(self.post(path, action="confirm", version="1").status_code, 409)
        self.assertEqual(self.snapshot(), before)

    @patch("workflow.now", return_value="2030-01-02 12:00:00")
    def test_uc10_cod_delivery_flows_into_tracking_and_reports(self, _clock):
        self.sign_in("customer", "demo-customer")
        order_id, _ = self.create_order()
        self.switch_role("kitchen-d1", "demo-kitchen")
        path = f"/kitchen/{order_id}"
        confirmed = self.post(path, action="confirm", version="1", follow=True)
        self.assertIn(b"Confirmed", confirmed.data)
        self.assertEqual(self.post(path, action="ready", version="2").status_code, 303)
        self.switch_role("shipper-d7", "demo-shipper7")
        path = f"/delivery/{order_id}"
        self.assertEqual(self.post(path, action="pickup", version="3").status_code, 404)
        self.switch_role("shipper-d1", "demo-shipper")
        self.assertEqual(self.post(path, action="pickup", version="3").status_code, 303)
        before = self.snapshot()
        self.assertEqual(self.post(path, action="deliver", version="4", cash="1").status_code, 400)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.post(path, action="deliver", version="4", cash="130000").status_code, 303)
        self.switch_role("customer", "demo-customer")
        track = self.client.get(f"/orders/{order_id}")
        self.assertIn(b"Delivered", track.data)
        self.assertIn(b"Collected", track.data)
        self.switch_role("manager", "demo-manager")
        today = "2030-01-02"
        self.assertIn(b"<td>130000</td>", self.report(start=today, end=today, scope="1").data)
        self.assertIn(b"<th scope=\"row\">Delivered</th><td>1</td>",
                      self.report("delivery", start=today, end=today, scope="1").data)

    def test_uc10_failure_records_reason_and_no_cod(self):
        self.sign_in("customer", "demo-customer")
        order_id, _ = self.create_order()
        self.switch_role("kitchen-d1", "demo-kitchen")
        self.post(f"/kitchen/{order_id}", action="confirm", version="1")
        self.post(f"/kitchen/{order_id}", action="ready", version="2")
        self.switch_role("shipper-d1", "demo-shipper")
        path = f"/delivery/{order_id}"
        self.post(path, action="pickup", version="3")
        before = self.snapshot()
        self.assertEqual(self.post(path, action="fail", version="4").status_code, 400)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.post(path, action="fail", version="4", reason="Customer absent", cash="130000").status_code, 303)
        with closing(connect(self.db_path, "ro")) as db:
            delivery = db.execute("SELECT outcome FROM deliveries WHERE order_id = ?", (order_id,)).fetchone()
            detail = db.execute("SELECT cash_collected_vnd FROM order_details WHERE order_id = ?", (order_id,)).fetchone()
            event = db.execute("SELECT reason FROM order_milestones WHERE order_id = ? AND version = 5",
                               (order_id,)).fetchone()
            self.assertEqual((delivery[0], detail[0], event[0]), ("failed", None, "Customer absent"))
