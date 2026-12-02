# Test strategy and fixtures

Run `cd backend; python -m pytest -q` and `cd frontend; npm ci; npm run build; npm test -- --run` after scripts created. Unit tests network-free with injected fake embeddings/NLI/LLM; test fake data explicitly not performance. Integration uses temp SQLite, real transaction/session logic, controlled clock. Separate `pytest -m model_smoke` with real downloaded models; record IDs/scores. Optional Playwright remote smoke, otherwise manual recorded steps. No production tests require API key unless explicit real provider smoke.

| Test | Expected |
|---|---|
| policy eight actions | precedence exact, low overwrite blocked |
| valid boundary and tx boundary | half-open; prior belief preserved |
| correction and merge | copy-on-write, evidence known-at |
| diamond/cycle BFS | unique affected IDs, deterministic path |
| failed write | no partial revisions, event or edges |
| duplicate key | same event, changed payload 409 |
| exact candidate + semantic | no same-slot miss |
| true NLI smoke | actual 3-label mapping, finite scores |
| malformed extraction/quote | validation or structured fallback |
| same slot two contexts | separate current answers |
| dispute | abstain with evidence |
| 2 sessions and resets | no cross-read/write |
| oversized, XSS, injection | bounded/sanitized/no trust escalation |
| UI select/refresh | real inspector and persistent record |
| provider outage | structured retrieval, status degraded |

Store test summaries with timestamp/commit. Real model nondeterminism tested using expected broad behavior, not exact probabilities. Run independent benchmark only after thresholds frozen.
