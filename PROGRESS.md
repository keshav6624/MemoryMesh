# Progress ledger — initially unimplemented

Update only after work occurs. Status vocabulary: NOT_STARTED / IN_PROGRESS / BLOCKED / VERIFIED / DEFERRED. Attach actual commands and artifact paths. No checkboxes pre-checked.

| M | Status | Evidence / next action |
|---|---|---|
| M0 | VERIFIED | G1 technical checks passed and the human confirmed verification on 2 Dec 2026. |
| M1 | VERIFIED | T03–T05 passed. The human reproduced all five scenarios and explicitly approved G2 and the local M1 commit on 2 Dec 2026. |
| M2 | VERIFIED | M2 COMPLETE. G3 VERIFIED on 2 Dec 2026 after independent human smoke reproduction, limitations review and confirmation-boundary regression. |
| M3 | VERIFIED | M3 COMPLETE. G4 VERIFIED after human smoke reproduction and approval on 2 Dec 2026. |
| M4 | VERIFIED | M4 COMPLETE. G5 VERIFIED after manual frontend workflow review and approval on 2 Dec 2026. |
| M5 | VERIFIED | M5 COMPLETE. G6/G7 VERIFIED after manual evaluation review and approval on 2 Dec 2026. See [M5 results](06-quality/M5_RESULTS.md). |
| M6 | NOT_STARTED | Verify Groq connectivity, expired-workspace cleanup and capacity before public deployment. Verify hosted persistence and session isolation at G8. |
| M7 | NOT_STARTED | Compliance and slides |
| M8 | NOT_STARTED | Demo and submission |

### M3 handoff at G4 sign-off

T08 and T09 are complete on base 3ed0f853. The human independently ran the M3 smoke, verified the canonical migration, two unique impacts, dependency paths and historical snapshot, and approved G4. The latest implementation validation passed 94 offline backend tests, four additional real CPU model tests and six frontend tests. M1, M2 and M3 smokes, Ruff, dependency consistency, TypeScript, build and whitespace checks passed. R1-R6 code/test evidence is mapped in 08-compliance/REQUIREMENTS_TRACEABILITY.md.

The human authorized the validated M3 commit and push to origin/main. M4 remains NOT_STARTED and awaits a separate implementation request.

Preserve Groq verification before deployment, M6 cleanup/capacity work, M2 structured fallback, accurate model health and M4 editable claim confirmation. The incidental terminal-output file is outside the intended change set. Reuse existing models and dependencies. The resource-constrained completion pass introduced only handoff documentation changes.

### M2 completion review · 2 Dec 2026

The actual Ollama rerun recovered 8/8 expected claims on the original ten cases, up from 4/8. The separate eight-case set returned 3/5 expected claims and two incorrect proposals. Each cohort had three correct abstentions. Public extraction remains a review step. Structured entry is available on misses or outage. The backend passed 87 offline tests plus 4 separately invoked real CPU tests. Six frontend tests passed. Local G3 evidence uses MiniLM, DeBERTa and Ollama. Hosted provider connectivity and human sign-off remain open. See the [development log](08-compliance/DEVELOPMENT_LOG.md) and [independent results](08-compliance/M2_INDEPENDENT.txt).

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

## 2026-12-02 08:57 UTC · M1 technical verification

- **T03** passed all eight policy branches, normalization, quote and authority checks.
- **T04** passed bitemporal boundaries, bounded correction, provenance, idempotent replay, concurrent writes, session isolation and injected-failure rollback.
- **T05** returned cited current and historical facts, requested review for ambiguous contexts, excluded quarantined assertions and abstained on unresolved disputes and missing evidence.
- **Validation** passed 59 backend tests including all 7 M0 tests, and all 5 frontend tests. Ruff, dependency consistency, frontend lint, typecheck and build passed. Five scenarios ran against temporary SQLite with live loopback HTTP. Scenario D used a private server-owned fixture for the write. See the [development log](08-compliance/DEVELOPMENT_LOG.md) and [reproduction steps](README.md#reproduce-m1-on-windows).
- **Gate** awaits human review and G2 approval. M2 is pending. Groq verification remains assigned to M2 and expired-workspace cleanup and capacity testing remain prerequisites for public deployment.

## 2026-12-02 11:49 UTC · Final M1 G2 technical audit

- **T03** passed the eight-action policy and duplicate-target regressions. Corroboration from a public source retained tier 0 on both eligible and quarantined lineages.
- **T04** passed merge-during-dispute snapshots, both remainders of a supported bounded supersession, correction boundaries, and database row counts after concurrent retries.
- **T05** abstained when competing current values occupied one exclusive slot, including a test database with a missing dispute marker. Compatible multivalued facts remained retrievable.
- **Checks** passed 66 backend tests, 5 frontend tests, all five live scenarios, Ruff lint and format, dependency consistency and Git whitespace checks. Live health reported a ready database, degraded service and uninitialized embedding/NLI. The smoke used a disabled LLM.
- **Gate** is technically ready. The human has reviewed the previous report. Manual reproduction and explicit approval of the audited implementation remain pending. Groq connectivity is due in M2. Expired-workspace cleanup and capacity verification are required before M6 public deployment. See the [audit log](08-compliance/DEVELOPMENT_LOG.md) and [manual procedure](README.md#reproduce-m1-on-windows).
