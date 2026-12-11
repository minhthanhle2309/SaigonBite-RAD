# SaigonBite operations prototype

Võ Tấn Tài / 524H0126 · Team F4

This local prototype demonstrates UC03, UC04, UC07, UC10, UC13 and UC16. Flask serves HTML forms and centralizes session and role checks. SQLite stores a portable database and enables this demo to run without a separate database server.

## Install and run

From the repository root, use Python 3.11+ with SQLite 3.37+:

```powershell
cd prototype
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app init-demo
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5055
```

Open `http://127.0.0.1:5055/`. Run `init-demo` once. It creates `instance/demo.sqlite3` using the [schema](schema.sql) and [synthetic seed](seed-demo.sql), and refuses to overwrite an existing database. The database is excluded from Git. Stop the server with Ctrl+C.

If you still have the original two-use-case database, run `python -m flask --app app upgrade-demo` with the installed environment. It preserves existing records and adds the workflow tables and menu.

| Demo account | Password | Access |
|---|---|---|
| Admin | `demo-admin` | Hub directory, create, view, update, archive |
| Manager, all hubs | `demo-manager` | Report generation for all hubs |
| Manager, District 1 only | `demo-d1` | Reports for District 1, even when selecting all permitted hubs |
| Customer / `customer` | `demo-customer` | Quote and confirm COD order, then track own order |
| Kitchen / `kitchen-d1` | `demo-kitchen` | Confirm or reject D1 orders and mark them ready |
| Shipper / `shipper-d1` | `demo-shipper` | Pick up assigned D1 orders and record outcome |

For the integrated demo, sign in as Customer, quote two D1 rice meals to a fictional address, and confirm the 130,000 VND order. Sign in as Kitchen D1, confirm and mark ready. Sign in as Shipper D1, confirm pickup, then complete delivery with COD 130,000. Sign back in as Customer to show committed milestones and COD collected. Run a D1 report for the date of this order to show its contribution.

## Demonstration

1. Sign in as Admin. Create `D3`, `District 3 Kitchen`, capacity `15`. Open its details and save capacity `18`. Archive the record and confirm the directory still lists it as archived.
2. Sign out and sign in as Manager, all hubs. Select dates 2026-12-10 through 2026-12-11 and run each report. With the original seed, sales is VND 215,000, workload is D1 = 2 and D7 = 3, and delivery is 2 successes and 1 failure with a 22.5-minute average for successes.
3. Sign in as Manager, District 1 only. Run sales for the same period with all permitted hubs. The demo returns VND 120,000. Select only 2026-12-11 to see the no-data result.

Browser captures: [UC13 hub directory](evidence/UC13-hub-directory.png) and [UC16 delivery performance](evidence/UC16-delivery-performance.png).

## Verification

Run `.\.venv\Scripts\python.exe -m unittest -v` from `prototype`. The tests call real routes with disposable SQLite databases. See the [Sections IV–V contribution and test results](../docs/final/tai-uc13-uc16-implementation.md).

## Proposed decisions and limits

- UC13 uses case-insensitive unique hub codes, a positive integer capacity cap, optimistic versions and archive-only removal. Archived hubs remain visible and retain their historical order links. Confirm the unit, thresholds, time of effect, authorization matrix, code rules, dependency constraints and retention policy with the team/client.
- UC16 uses inclusive calendar dates in Asia/Ho_Chi_Minh. Sales is based on delivered order totals by **order placement** date. Hub workload counts orders placed, including rejected and cancelled orders. Delivery performance uses **completion** date and pickup-to-completion time for successes. Confirm the KPI definitions, status mapping, date basis, scope permissions and data-quality rules. Results use the current hub names and a database read snapshot. Reporting exports and schedules are outside the prototype.
- The integrated ordering flow supports one catalog item per order, COD, and a single fictional address. A demo-only Ready action assigns a shipper by hub. Online payment, delivery fees/distance, vouchers, registration, full kitchen preparation and production dispatch remain out of scope. The initial report history is synthetic. Use only fictional data and loopback binding.
- AI assistance: Codex helped implement, test and document this prototype. Team member review and the team's AI Usage Log entry are pending.
