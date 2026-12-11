# Sections IV–V · UC13 and UC16 implementation evidence

Võ Tấn Tài · 524H0126 · SaigonBite Team F4 · 11 December 2026

This contribution updates the Part 3 evidence for UC13 and UC16. It covers the local prototype and synthetic data. UC03, UC04, UC07 and UC10 remain at the design stage in this contribution.

## IV. System Requirements Implementation

### 4.1 Design classes for the subsystem

| Design responsibility | Prototype implementation |
|---|---|
| HubManagementView and ManagementReportView | [HTML page](../../prototype/templates/page.html) renders hub forms and report filters, results and errors. |
| HubManagementController and ManagementReportController | [Flask routes](../../prototype/app.py) check roles, validate CSRF on writes, call application operations and return redirects or status pages. |
| Hub validation and removal policy | [Hub operations](../../prototype/model.py) validate code, name and capacity. SQLite rejects duplicate codes. A version predicate prevents stale updates. Archive sets a flag and retains foreign keys. |
| Report access, definition and aggregation | The report catalog defines the three metrics. `produce_report` checks period and authorized scope before SQL aggregation and returns the calculation basis and data status. The route opens a read-only connection and transaction. |

### 4.2 Package diagram for the subsystem

```mermaid
flowchart LR
    View["View: page.html"] --> Routes["Controller: app.py"]
    Routes --> Model["Operations and data access: model.py"]
    Model --> DB[("SQLite: hubs, orders, deliveries")]
```

### 4.3 Implementation

**4.3.1 Persistence mapping.** Hub → `hubs`. The Order projection → `orders`, with a required `hub_id` foreign key. The delivery projection → `deliveries`, with `order_id` as the primary and foreign key. ManagementReport is a result assembled for display. The prototype has no report table.

**4.3.2 Updated interaction traces.** UC13 `updateHub` sends the Hub ID, submitted values and expected version. The route checks the Admin session and CSRF token. The repository validates values and issues a parameterized update conditioned on ID, version and active status. It returns the applied change or a validation, conflict, not-found or storage outcome. UC16 `produceReport` sends the type, inclusive date range and hub scope. The route checks the Manager session. The model validates filters, limits hub IDs to authorized scope, queries a SQLite snapshot and returns complete, empty, incomplete or unavailable feedback.

**4.3.3 UI design.** The [Admin directory](../../prototype/evidence/UC13-hub-directory.png) maps to `listHubs` and `createHub`. Each hub has a details, edit and archive page. The [Manager report screen](../../prototype/evidence/UC16-delivery-performance.png) maps to `listAvailableReports` and `produceReport`.

**4.3.4 SQL.** [schema.sql](../../prototype/schema.sql) creates the tables, indexes and constraints. [seed-demo.sql](../../prototype/seed-demo.sql) inserts two hubs, five orders and three delivery records for 10–11 December 2026. All rows are synthetic. The order status mapping is for the demo.

**4.3.5 Classes and methods.** [app.py](../../prototype/app.py) contains the route controllers and demo login. [model.py](../../prototype/model.py) contains `HubRepository`, the report definitions and read-only aggregation.

**4.3.6 Integration.** UC13 updates the hub directory that UC16 uses for report scope and labels. Historical reports can still use archived hubs. Order and delivery workflows were not implemented in this contribution.

## V. System Testing, Deployment and Demonstration

### 5.1 Executed postcondition tests

Run `python -m unittest -v` from `prototype`. Observed on Windows with Python 3.14.3, Flask 3.1.3 and SQLite 3.50.4: **8 passed, 0 failed**. Every test uses a fresh disposable SQLite database and the demo seed. Source snapshots compare SQLite dumps before and after the relevant requests.

| Test and input | Expected | Observed |
|---|---|---|
| UC13 create D3 at capacity 15, read, edit to 18 with v1, then resubmit a v1 update | Create v1. Read leaves data unchanged. Edit creates v2. Stale write fails and preserves v2. | D3 returned with capacity 15/v1. Read preserved snapshot. Capacity 18/v2 persisted. Stale returned HTTP 409 and preserved data. |
| UC13 zero capacity, duplicate D1, hub ID 999, missing CSRF token | 400, 409, 404 and 400 with no database change. | All statuses matched, including 404 on update of ID 999. Database snapshots matched. |
| UC13 archive D1 with v1, attempt edit, then run sales for D1 | Hub archived. Orders and deliveries retained. Editing fails. Historical report remains available. | D1 archived at v2. Two linked orders remained, checked delivery remained, foreign-key check passed. Edit returned 409. D1 sales remained 120,000 VND. |
| Anonymous access and cross-role requests | 403 with no protected hub details or mutation. | 403 returned and database snapshot matched. |
| UC16 all hubs, 10–11 December, all three report categories | Sales 215,000 VND. Workload D1 = 2 and D7 = 3. Delivery 2 successes and 1 failure, 22.5 minutes on average for successes. No writes. | All three reports returned HTTP 200 with those values. Database snapshot matched. |
| UC16 District 1 manager, unauthorized D7, invalid dates/type, empty 11 December range | All permitted resolves to D1. Unauthorized scope denied. Invalid filters rejected. Empty reports show no data. | D1 sales 120,000 VND. D7 returned 403. Invalid filters returned 400. Empty returned 200 with explicit no-data text and no sales total. Snapshot matched. |
| UC16 missing delivered order total, then unavailable database | Withhold partial sales total and show incomplete status. Unavailable storage returns 503. | Incomplete result displayed no total. Storage failure returned 503 with a readable error. Snapshot matched. |
| Reinitialize an existing demo database | Refuse to overwrite. | Reinitialization was rejected and the snapshot matched. |

### 5.2 Local deployment

The demo was initialized and served over loopback using Flask's development server. The [README](../../prototype/README.md) contains setup and demo credentials. Hosting outside the local machine was not verified.

### 5.3 Browser demonstration

Chrome opened the live local server and signed in as Admin, displayed the [UC13 directory](../../prototype/evidence/UC13-hub-directory.png), signed out, signed in as Manager and ran the [UC16 delivery performance report](../../prototype/evidence/UC16-delivery-performance.png). The displayed result matched the test dataset.

### Decisions to confirm

Hub capacity unit, threshold and effective time. Archive and retention policy. Per-operation and per-hub permissions. Report metrics, period and status mapping. Data quality and export rules. UC13/UC14 ownership reconciliation. The setup and test results apply to this prototype's proposed rules and seed.
