# Team F4 prototype verification

Võ Tấn Tài (524H0126) integrated the runnable prototype using the team's original analysis models. Khang owns the UC03/04 analysis and Thành owns the UC07/10 analysis. The demo selects COD and a one-item catalog order. It preserves the original model files.

| Check | Input | Expected | Observed |
|---|---|---|---|
| UC03 quote, confirmation and replay | Two D1 rice meals at 65,000 VND each, fictional address, same request key | Pending order and one persisted quote snapshot | 130,000 VND and one order. Replay returned the same ID. Changed price and filled capacity returned 409 without a write. |
| UC04 tracking | Own and foreign order IDs under two customer accounts | Own milestones and no protected data for other customers | Owner received 200 with milestones. Foreign and absent orders returned 404. Database snapshot matched. |
| UC07 kitchen decision | D1 order, wrong hub, blank reason, valid rejection | Enforce hub and reason. Record rejection and block stale changes. | HTTP 404 and 400 for invalid cases. Rejection reason persisted, and stale confirmation returned 409. The integrated case also confirmed a pending order. |
| UC10 pickup and outcome | Assigned D1 shipper, wrong shipper, incorrect and correct COD, separate failure | Enforce assignment, record pickup and one final outcome, collect COD only on success | Wrong shipper returned 404. Incorrect COD returned 400 and preserved data. Correct COD produced Delivered and tracking displayed Collected. Failure saved its reason and left COD unset. |
| UC13 and UC16 | Synthetic seed and postcondition tests | Preserve archived records and source data. Enforce scopes and return exact aggregates | Original eight checks passed. The integrated test also confirmed that a newly delivered D1 order appears in both tracking and reporting. |

Executed `python -m unittest -v` on Windows, with Python 3.14.3, Flask 3.1.3 and SQLite 3.50.4. **14 passed, 0 failed.** The test that feeds a new order through reporting uses a fixed date distinct from the original seed. Ran `python -m flask --app app upgrade-demo` against the existing local demo database and observed successful installation.

Run and demonstrate from [prototype/README.md](../../prototype/README.md). This is a local integration demonstration. External hosting, real payments, complete policies and all alternative paths were outside the tested scope. To confirm: capacity policy, formal state vocabulary, retention, fees and pricing, assignment, report KPIs and approval of the UC13/UC14 ownership change. AI assisted implementation and verification with Codex.
