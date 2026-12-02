# Progress ledger — initially unimplemented

Update only after work occurs. Status vocabulary: NOT_STARTED / IN_PROGRESS / BLOCKED / VERIFIED / DEFERRED. Attach actual commands and artifact paths. No checkboxes pre-checked.

| M | Status | Evidence / next action |
|---|---|---|
| M0 | VERIFIED | G1 technical checks passed and the human confirmed verification on 2 Dec 2026. |
| M1 | NOT_STARTED | Implement core transaction and temporal store |
| M2 | NOT_STARTED | Smoke real models and provider adapters, including Groq connectivity with approved credentials |
| M3 | NOT_STARTED | Add graph and impact |
| M4 | NOT_STARTED | Connect UI |
| M5 | NOT_STARTED | Execute held-out tests/benchmarks |
| M6 | NOT_STARTED | Verify expired demo workspace cleanup before public deployment, then deploy and verify |
| M7 | NOT_STARTED | Compliance and slides |
| M8 | NOT_STARTED | Demo and submission |

Session entry format: UTC timestamp; milestone; files changed; commands + exit status; tests passed/failed; human verification; next task; risks. Keep failed attempts visible. Record known limitations rather than marking them as done. Harness authoring is planning only.

## 2026-12-02 07:40:03 UTC · M0

- **T01** — Verified Git, Python, Node, npm, SQLite and local Ollama on this Windows host. Installed pinned local dependencies, built and type-checked the frontend, and verified the live `GET /api/health` response through Uvicorn and Vite. One direct Ollama smoke returned the expected JSON.
- **T02** — Added schema v1, per-session simulated seeds, and `POST /api/session`. Verified persistence across app restart, cookie reuse and expiry, distinct workspaces, cross-workspace foreign key rejection, fixture rollback and production origin validation.
- **Checks** — Backend pytest 7 passed and Ruff lint/format exited 0. Frontend clean install, lint, typecheck and build exited 0, and Vitest 5 passed. Browser verified session creation, outage and recovery, with viewport widths 390, 1280 and 1440 checked for horizontal overflow. Full paths, commands, and initial failures are in the [development log](08-compliance/DEVELOPMENT_LOG.md).
- **Human verification** — Follow the [Windows run instructions](README.md#run-the-m0-foundation-on-windows), review the working tree and commit M0. M1 starts with structured ingestion after approval. Groq access, public hosting, and application model integration remain unverified at this gate.

## 2026-12-02 07:52 UTC · G1 sign-off

- **T01** — Git and toolchain verified. The fresh Uvicorn smoke returned HTTP 200 with `db=ready` and `status=degraded`. Embedding, NLI, and LLM integrations reported `not_initialized`.
- **T02** — Backend pytest passed 7 tests. The live session smoke verified reuse of the same workspace by cookie, an independent workspace from a second client, and the simulated fixture.
- **Acceptance** — Frontend lint, typecheck, and build passed. Vitest passed 5 tests. The human confirmed review of the diff, reproduction of the local health and session flow, and review of the test results. See the [development log](08-compliance/DEVELOPMENT_LOG.md).
- **Follow-ups** — Verify Groq connectivity during M2. Verify that expired demo workspaces can be reclaimed safely before public deployment. M1 remains `NOT_STARTED`.
