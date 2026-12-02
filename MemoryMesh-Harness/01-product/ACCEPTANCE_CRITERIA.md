# Acceptance criteria

| ID | Given / when | Then |
|---|---|---|
| A1 | Server A prod runtime 3.10, trusted 3.12 update dated Nov 25 | Current 3.12, Nov 20 3.10; old revision auditable |
| A2 | Later unverified 3.9 same slot | Quarantine, active 3.12 unchanged |
| A3 | Staging 3.10 | Coexist, prod unaffected |
| A4 | Equivalent claim same interval | Merge evidence, no duplicate fact |
| A5 | Equal authority conflicting overlapping assertions without explicit update | Dispute, default query abstains |
| A6 | Late correction recorded Dec 2 effective Nov 20 | Snapshot known Nov 25 reflects previous belief, known Dec 2 corrected |
| A7 | Diamond dependency graph + cycle | Each impacted ID once; unrelated unchanged; flags review |
| A8 | Quote absent, invalid date/unsupported predicate | Reject or return review error; no write |
| A9 | Provider down | Structured ingestion and retrieval available; model fallback labelled |
| A10 | Two independent sessions | No cross-session reads, writes, reset or graph edges |
| A11 | Missing benchmark artifact | UI says not run, no numbers |
| A12 | Judge enters valid unfamiliar supported claim | Actual NLI/engine result returned, visible trace |
| A13 | Refresh/restart persistent host | Own session data persists until expiry; public URL loads |

All P0 acceptance tests must pass before claiming complete. A13 deployment part may be deferred with disclosure if host not feasible. Use deterministic fake providers only in tests, separate real smoke. See quality gates.
