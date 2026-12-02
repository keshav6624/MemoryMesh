# Chronological development log

**G3 VERIFIED · M2 COMPLETE · 2 Dec 2026.** The human independently ran the M2 smoke and reviewed the extraction limitations. Codex verified the separate preview and ingestion routes against the API and extraction contracts. A new offline regression reproduced the incorrect Java subject with a provider double. Extraction and attempted submission of the whole preview left memory unchanged. A reviewed submission with an absent quote returned 422. Explicit submission of the edited claim persisted the corrected subject with public authority 0. No production code change was required for sign-off. From backend, python -m pytest -q passed 88 tests in 23.43 s (previously 87), ruff check . passed and ruff format --check . passed on 40 files. Previous separately run real CPU tests (4) and frontend tests (6) remain the recorded evidence. Original extraction improved from 3/7 to 7/7 supported inputs; independent extraction matched 3/5 with two incorrect interpretations. Local Ollama and deterministic outage fallback were verified. Groq remains unverified. M4 T11 requires editable claim review and explicit confirmation. Historical transcripts and intermediate trials are retained.

## 2026-12-02 · M2 implementation and G3 completion review

M1 base `b9191262027fc4aaaf6c1d2f83dc205cd761cf30`. The interrupted implementation supplied the local CPU model adapters, workspace-scoped hybrid retrieval, Ollama/Groq adapters and real-model smoke scripts. This completion pass reused the installed environment and weights. It investigated misses, added a bounded extraction repair, stricter evidence checks, fixed evaluation expectations and reran regression and live validation. Human G3 approval is pending.

### Files in the M2 working tree

| Area | Created | Modified |
|---|---|---|
| Inference | `backend/app/intelligence/{assets,neural,provider,service,tasks}.py` | `backend/app/{api/memory,api/routes,core/config,main,memory/ingestion,memory/retrieval,schemas/foundation,schemas/memory}.py` |
| Tools and tests | `backend/scripts/{download_models,smoke_m2,smoke_m2_cases}.py`, `backend/tests/{conftest,model_smoke_m2,unit/test_intelligence}.py` | `backend/{pyproject.toml,requirements.txt,scripts/smoke_m1.py,tests/integration/test_memory.py}` |
| Frontend and configuration | | `.env.example`, `frontend/src/{App.tsx,services/foundation.ts,services/foundation.test.ts}` |
| Documentation and evidence | Baseline `M2_EXTRACTION.txt`, `M2_SMOKE.txt`, four development trial transcripts, `M2_EXTRACTION_REVIEW.txt`, `M2_INDEPENDENT.txt` and `M2_SMOKE_REVIEW.txt` under `08-compliance/` | `README.md`, `PROGRESS.md`, `DECISIONS.md`, `08-compliance/{DEVELOPMENT_LOG,AI_USAGE,REQUIREMENTS_TRACEABILITY,THIRD_PARTY_NOTICES}.md` |

### Extraction investigation

The baseline Ollama responses parsed successfully on all ten original inputs. Three of the six empty lists were misses on supported inputs. One migration was misread as installed software and failed evidence validation. The model and its instructions influenced these failures; the evidence does not isolate an effect of model size. Temperature, model, weights, token budget and public ingestion contract were held constant. No fine-tuning or new dependency was used.

| Original-cohort development run | Correct / 8 expected claims | Incorrect returned claims | Empty abstentions / 3 | Observation |
|---|---:|---:|---:|---|
| [Baseline](M2_EXTRACTION.txt) | 4 | 0 | 3 | Three supported inputs fully correct. One invalid migration rejected. |
| [Short mapping examples](M2_EXTRACTION_TRIAL.txt) | 2 | 5 | 1 | A verbatim quote could accompany a swapped entity and value. |
| [Full JSON examples](M2_EXTRACTION_TRIAL2.txt) | 3 | 4 | 0 | Role mapping improved on individual cases. Missing dates and attempted unsupported proposals remained. |
| [Required date and intent fields](M2_EXTRACTION_TRIAL3.txt) | 5 | 2 | 0 | Recovered explicit and relative migrations; one two-fact response used string values for null bounds. |
| [First bounded-repair run](M2_EXTRACTION_TRIAL4.txt) | 7 | 0 | 3 | One repair returned the then-generic provider/schema error. This evaluation exited 1. The old error cannot distinguish transport from schema failure retrospectively. |
| [Final bounded repair](M2_EXTRACTION_REVIEW.txt) | 8 | 0 | 3 | All seven supported inputs fully correct, including both facts in the multi-sentence input. Three second attempts. |

The final repair schema requires nullable date fields and an intent. Application date parsing enforces supported timestamps and half-open bounds. Explicit role and date checks reject certain verbatim-but-wrong proposals. The app retains interactive confirmation and structured entry because paraphrases can still mislead the model. Each evaluation compares all normalized semantic fields and checks that returned evidence is a verbatim substring. An incorrect substitution counts as both an extra claim and a missing expected claim. Schema or evidence errors are reported separately from clean abstentions.

### Commands and results

All Python commands used `backend/.venv/Scripts/python.exe` with `backend/` as the working directory unless noted.

| Check | Actual command | Outcome |
|---|---|---|
| Offline complete suite | `-m pytest -q` | 87 passed in 20.82 s, exit 0. Covers M0/M1, injected provider failures, invalid schema and evidence, repair accounting, public source tier, snapshot visibility, workspace isolation and citation checks. |
| Real CPU tests, separately collected | `-m pytest -q tests/model_smoke_m2.py -m model_smoke` | 4 passed in 33.96 s, exit 0. Torch emitted one upstream JIT deprecation warning. |
| Python quality | `-m ruff check .`, `-m ruff format --check .`, `-m pip check` | All exited 0. Forty files formatted; no broken requirements. |
| Frontend from `frontend/` | `npm.cmd run test`, `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run build` | All exited 0. Six Vitest tests passed. Vite built 18 modules. |
| M1 live regression | `-m scripts.smoke_m1` | Five scenarios passed against loopback Uvicorn. A/D preserved the historical cutoffs, B quarantined, C required context and E abstained. |
| Real local extraction | `-m scripts.smoke_m2_cases --set original`, `-m scripts.smoke_m2_cases --set independent` | See the scored transcripts. Deliberate pacing between inputs is excluded from latency. The baseline records provider duration; the reruns also record request wall time including any repair. |
| Real application smoke | `-m scripts.smoke_m2` | Temporary SQLite, in-process FastAPI HTTP routes, real CPU models and loopback Ollama. Original and review transcripts are retained separately. |
| Cloud | Loaded project settings and printed only credential presence | False. No cloud request was made. Groq connectivity and account-specific model compatibility remain unverified. G3 specifies a provider schema test or disclosed outage; the local provider supplies that test. |

CPU Torch 2.15.0+cpu, Transformers 4.57.6, NumPy 2.5.5, tokenizers 0.22.2, safetensors 0.8.0, SentencePiece 0.2.3, HTTPX 0.29.0 and Groq 1.7.0 were present. The pinned model directories totaled 91,335,697 bytes for MiniLM and 292,012,496 bytes for DeBERTa. The local Ollama inventory reported 2,019,393,189 bytes for `llama3.2:3b`. A restricted loopback status request timed out; the permitted local-service check succeeded. The smoke reports backend peak working set separately from Ollama.

### Final observed results

Both scored cohorts and the FastAPI smoke exited 0. The original ten cases used 13 model calls. All 8 expected claims and all 3 abstentions matched. One invalid migration proposal and two empty responses triggered successful repairs. Median request latency was 7.991 s (2.423–16.954 s). Baseline single-call provider latency was 2.172–14.297 s with a median of 2.805 s.

The [independent run](M2_INDEPENDENT.txt) used 11 calls for eight cases. Five inputs were supported. Three claims matched, two expected claims were missed and two incorrect claims were returned. Three other inputs correctly abstained, one each for ambiguity, unsupported content and an adversarial instruction. One invalid migration proposal was rejected and repaired. Both cohorts had zero final schema failures, zero terminal validation errors and verbatim quotes for all returned claims. Claim precision/recall was 100%/50% at baseline, 100%/100% on the final original cohort, and 60%/60% on the independent cases. The independent errors were a subject of `Java` instead of `the compiler on Atlas` and an `ASSERT` intent on an explicit bounded correction. The latter returned both date bounds correctly. The independent median was 11.090 s (2.886–23.391 s). These are small synthetic engineering probes; the release evaluation remains due at M5.

In the [real application smoke](M2_SMOKE_REVIEW.txt), MiniLM ranked runtime evidence 0.547178 versus 0.028097 for unrelated evidence. The 384-dimensional cold embedding comparison took 10.645 s. Forward NLI maxima were contradiction 0.998658 (open/closed, 747 ms), entailment 0.989641 (dog running/animal moving, 139 ms), and neutral 0.943291 (open door/blue wall, 134 ms). Timings include both NLI directions. Peak backend working set was 636,690,432 bytes (607.2 MiB), excluding the separate Ollama service.

The public Python 3.9 proposal took 10.922 s. Its conflict scored 0.992789 contradiction and deterministic policy quarantined it. The raw question parser incorrectly proposed `interpreter` as the entity. The workspace-scoped preview anchored the explicitly named Server A and production for review (8.656 s). Confirmed filters followed by semantic ranking yielded an Ollama answer of Python 3.12 with the eligible citation (7.532 s). The Nov 26 query as known Nov 27 returned Python 3.10. Missing context yielded review, and the equal-authority dispute abstained. Disconnecting the test application's provider returned HTTP 503, degraded health and a cited deterministic historical answer.

Git verification used `git diff --check`, `git diff --cached --check` and `git diff --no-index --check -- /dev/null <path>` for each intended new file. The audit also checked ignore rules and inspected intended files for binary contents, sensitive paths and common credential signatures. The incidental terminal-output file remains outside the intended changes. The index is empty. Expired-workspace cleanup and capacity verification remain prerequisites for M6 public deployment. The [Windows verification procedure](../../README.md#reproducibility) covers the outstanding human G3 review.

**G2 sign-off, 2 Dec 2026.** The human supplied the five-scenario output and explicitly approved G2 and the local M1 commit. The final pre-commit regression run passed all 66 backend tests.

Actual initial entry: 2026-12-02, AI-assisted planning harness generated; implementation not started or verified in this package. Human review pending. Do not manufacture prior entries or claim code completed.

For each work session record: timestamp UTC/IST; task ID; intent; actual files/commit; AI tool use; tests/commands and exit results; design choices; bugs/fixes; unresolved limitations; human explanation and next step. Link benchmark artifacts and screenshots when generated. Keep private registration/contact info outside public log. Use accurate dates; avoid backdating. Log source changes, license review and provider selection. Keep failed attempts if relevant; do not rewrite them into success. Final entry records submitted commit and receipt locally (redact personal info). This is an engineering evidence log, not a guarantee of originality or selection.

## 2026-12-02 07:40:03 UTC · M0 · T01 and T02

Built the local application foundation with Codex. Starting checkout `e133693` on `master` was clean. M0 changes are in the working tree for human review.

### Files

- Backend entrypoint `backend/app/main.py`, route and error handling in `app/api/{routes,errors}.py`, settings, clocks and error types in `app/core/{config,clock,errors}.py`, models, migration, fixtures and sessions in `app/database/{models,schema,fixtures,sessions}.py`, and DTOs in `app/schemas/foundation.py`. Added package initializers under `app/`, `app/api/`, `app/core/`, `app/database/`, and `app/schemas/`.
- Backend tooling `backend/pyproject.toml`, `backend/requirements.txt`, `backend/requirements-dev.txt` and `backend/tests/integration/test_foundation.py`.
- Frontend `frontend/{package.json,package-lock.json,tsconfig.json,vite.config.ts,eslint.config.js,index.html}`, `frontend/src/{App.tsx,main.tsx,styles.css}`, and `frontend/src/services/{foundation.ts,foundation.test.ts}`. The app imports the existing Precision Light CSS tokens.
- Updated `.env.example`, `README.md`, `DECISIONS.md`, `PROGRESS.md`, and the development and AI usage logs.

### Commands and observed results

| Check | Actual commands or action | Result |
|---|---|---|
| Checkout and host | `git status --short --branch`, `git log -4 --oneline`, `git remote`, Python disk and SQLite checks, Node OS info | Git 2.56.1.windows.1, i5-13500H reported 16 logical CPUs and 16,852,705,280 bytes of OS-visible RAM. SQLite 3.49.1. C: had about 412 GB free at inspection. No Git remote configured. |
| Toolchain | `python --version`, `py -0p`, `node --version`, `npm.cmd --version`, `npx.cmd --version`, `git --version` | Python 3.12.10, Node 26.12.1 and npm/npx 11.20.0 worked. The `py` launcher reported no registered interpreters. Direct Python and `.venv\Scripts\python.exe` worked. CIM and AppX queries were denied in the sandbox. |
| Python dependencies | `python -m venv backend/.venv`, `.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple --timeout 15 --retries 1 --disable-pip-version-check --no-cache-dir -r requirements-dev.in`, `pip freeze`, `pip install --dry-run --no-index --disable-pip-version-check -r requirements-dev.txt`, `pip check` | 0 for installation, freeze, pinned dry run and dependency check. The temporary installer inputs were replaced by the pinned requirements files. All listed requirements matched the installed environment. The initial restricted `pip index versions fastapi` failed with code 1. The official index query succeeded after escalation. |
| npm dependencies | `npm.cmd view vite version engines`, `npm.cmd install --save-exact react@19 react-dom@19`, `npm.cmd install --save-dev --save-exact` with the Vite, TS, type, lint and test packages, followed by `npm.cmd install --save-dev --save-exact --fetch-retries=1 eslint@10 @eslint/js@10 typescript@~6.0`, and `npm.cmd ci` | Initial restricted registry query exited 1 with ENOTFOUND. Official registry query and installs succeeded after escalation. The first install warned ESLint 9 was unsupported. ESLint 10 and compatible TS replaced it. Final clean install exited 0 and npm reported 0 vulnerabilities in its registry check. |
| Backend quality | `.venv\Scripts\python.exe -m pytest -q --durations=5`, `-m ruff check app tests`, `-m ruff format --check app tests` | Final 0 for each, 7 tests passed. First pytest exited 1 with 6 passed. The invalid-cookie request had cleared the same client's cookie before the expiry assertion. Tests now use separate clients and the supported HTTPX ASGI transport, which also removed the TestClient deprecation warning. First Ruff check exited 1 for six formatting/import findings. Fixed and rechecked. |
| Frontend quality | `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run build`, `npm.cmd test -- --run` | 0 for each. Vite wrote the compiled bundle to ignored `frontend/dist/`. Vitest passed 5 unit tests. |
| Live HTTP and browser | `.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` using a dedicated ignored smoke DB, `npm.cmd run dev -- --strictPort`, PowerShell `Invoke-WebRequest` and `Invoke-RestMethod`, in-app browser | Uvicorn and Vite started. Direct and proxied health returned 200 with `db=ready`, `status=degraded`, and Ollama integration `not_initialized`. Session POST through Vite returned the same workspace with the same cookie and a distinct workspace with another cookie jar. The browser opened the fixture with Enter, showed the outage after Uvicorn stopped, and recovered on retry after Uvicorn restarted on the same DB. No horizontal overflow at 390×844, 1280×720, or 1440×900. The loopback probe exited 0. Both services exited 1 after deliberate Ctrl+C. |
| Example environment | Loaded `.env.example` with `Settings(_env_file=ROOT / ".env.example")` in the virtual environment | 0. Relative database path resolved from the repository root. Ollama was selected and the example cloud key was empty. |
| Real local model | Absolute Windows `ollama.exe --version` and `ollama.exe list`, then one loopback `Invoke-RestMethod` request each to `/api/tags` and `/api/chat` | Bare `ollama` was missing from the sandbox PATH. The absolute executable printed client 0.40.19. Restricted service connection failed, then escalated list and HTTP smoke each exited 0. `llama3.2:3b` ID `a80c4f17acd5`, approximately 2.0 GB on disk. Synthetic structured request returned `{"runtime":"Python 3.10"}`. |
| Working tree | `git diff --check`, `git check-ignore`, and targeted `rg` scan | Whitespace check and ignore verification exited 0. Targeted scan found no Groq key or private-key pattern in the new app files. Git emitted its Windows line-ending normalization notice. |

### Decisions and limitations

- Dependencies are recorded in the Python requirements and npm lockfile. The principal installed backend packages include FastAPI 0.165.0, SQLAlchemy 2.1.9, Pydantic 2.14.4, pydantic-settings 2.16.3 and Uvicorn 0.55.0. The frontend used React 19.3.1, Vite 8.4.1, TypeScript 6.0.3, ESLint 10.16.0 and Vitest 4.1.12. The test-only stack includes HTTPX, pytest and Ruff. SQLite came with Python.
- The fixture is synthetic. The token authorizes only its workspace, and composite foreign keys enforce the same boundary for dependent rows. Its valid time records when a baseline claim applies. Recorded time places each fixture event in the simulated timeline, and observed time records the actual server audit time. See ADR-011.
- The public SpectoV project and AI disclosure rules were checked against the [official rules](https://snh.hiringspectov.com/rules/) and [AI challenge](https://snh.hiringspectov.com/tracks/ai/). Final license verification and release evidence are pending.
- Groq credentials and online hosting were not exercised. Docker and Railway commands were absent from the inspected PATH. The contracted MiniLM and DeBERTa model directories were absent from the inspected standard and configured Hugging Face caches. Provider adapters, MiniLM/NLI, ingestion, graph behavior, benchmark runs and deployment are later milestones. No model packages or weights were installed in M0.
- Human gate verification and commit are pending. Reproduce from the [Windows run instructions](../../README.md#getting-started), then review the working tree before M1.

## 2026-12-02 07:52 UTC · M0 G1 sign-off

Reviewed the staged foundation against T01, T02, and the G1 evidence requirements. Application files matched the index during validation. The human confirmed diff review, local health and session reproduction, and review of the test results.

| Check | Evidence |
|---|---|
| Repository | `git status --short --branch --untracked-files=all`, `git diff --cached --check`, and `git check-ignore -v` verified the candidate and local artifact exclusions. The cached whitespace check exited 0. Windows LF-to-CRLF notices were informational. The sample key is blank. The staged file `tatus --short --untracked-files=all` held Git warning and summary output and was removed from the index with `git restore --staged`. The file was preserved locally. |
| T01 live health | Uvicorn started on loopback with a temporary database. HTTP 200 confirmed `db=ready`, `status=degraded`, `mode=ollama`, and `not_initialized` for embedding, NLI, and LLM. The smoke exited 0. The previous direct Ollama inference result remains recorded above. |
| T02 schema, seed, and session | With the backend virtual environment, `python -m pytest -q` passed 7 tests and exited 0. The live smoke also verified cookie reuse, a separate workspace for the second client, and a simulated fixture. |
| Quality | Backend `python -m ruff check app tests`, `python -m ruff format --check app tests`, and `python -m pip check` exited 0. Frontend `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run build`, and `npm.cmd test -- --run` exited 0. Vitest passed 5 tests. |

M0 G1 verification is complete. M2 tracks Groq connectivity on approved credentials. The hosting gate requires verified expired-workspace cleanup before public deployment. M1 has not started.

## 2026-12-02 08:57 UTC · M1 · T03–T05

Base commit `ed56f7239a9e79f873f31bad16a2fbfd410e1c96` on `main`. T03–T05 are implemented locally. Review the full set of new files as well as tracked diffs. G2 awaits human approval.

### Files

| Change | Paths |
|---|---|
| Created normalization, pure policy and schemas | `backend/app/core/claims.py`, `backend/app/core/arbitration.py`, `backend/app/schemas/memory.py` |
| Created transaction, ingestion, fixture and retrieval services | `backend/app/memory/__init__.py`, `backend/app/memory/transaction.py`, `backend/app/memory/ingestion.py`, `backend/app/memory/demo.py`, `backend/app/memory/retrieval.py` |
| Integrated API | Created `backend/app/api/memory.py`. Modified `backend/app/api/routes.py` and `backend/app/main.py` for shared origin policy, router registration and standard validation errors. |
| Created tests and manual smoke | `backend/tests/unit/test_arbitration.py`, `backend/tests/integration/test_memory.py`, `backend/scripts/smoke_m1.py` |
| Updated documentation | `README.md`, `PROGRESS.md`, `DECISIONS.md`, `08-compliance/DEVELOPMENT_LOG.md`, `08-compliance/AI_USAGE.md`, `08-compliance/REQUIREMENTS_TRACEABILITY.md` |

### Commands and observed results

Backend commands below used `.\.venv\Scripts\python.exe` from `backend/`. Frontend commands ran from `frontend/`.

| Check | Command | Outcome |
|---|---|---|
| Backend regression | `python -m pytest -q` | Exit 0. 59 passed in 13.05 s in the final run. Seven M0 integration cases, 31 M1 unit cases and 21 M1 integration cases. |
| Lint and formatting | `python -m ruff format app tests scripts`, `python -m ruff check app tests scripts`, `python -m ruff format --check app tests scripts` | Final exit 0 for each. 29 Python files passed formatting. An earlier lint run flagged two long lines in the smoke script. Split the lines and reran. |
| Dependencies | `python -m pip check` | Exit 0, no broken requirements. M1 used the installed packages. |
| Frontend regression | `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run build`, `npm.cmd test -- --run` | Exit 0 for each. Vitest passed all 5 M0 tests. |
| API integration | `python -m scripts.smoke_m1` | Exit 0. Loopback Uvicorn, fresh temporary SQLite, assertions on actions, values, abstention, citations and correction boundaries. |
| API schema | Generated `app.openapi()` with the backend virtual environment | Exit 0. Seven paths registered including the two M0 paths. The query validation response references the standard error schema. |
| Git | `git status --short --branch --untracked-files=all`, `git diff --check`, `git diff --cached --check`, `git check-ignore -v` | Checked pending paths, whitespace and ignore matches for environment, dependencies, caches, DB, weights and build output. The pre-existing terminal-output file remains local and untracked. |

### Five executed scenarios

| Scenario | Observed result |
|---|---|
| A. Trusted migration | `SUPERSEDE`. Current production returned Python 3.12. For valid Nov 26, known Nov 27 returned 3.10 and known Nov 28 returned 3.12. Exact evidence from the simulated infrastructure source was “Server A migrated to Python 3.12 in prod effective 2026-11-25.” |
| B. Untrusted contradiction | `QUARANTINE` with `LOW_AUTHORITY` and `NLI_UNAVAILABLE`. Production still returned Python 3.10. |
| C. Context coexistence | `COEXIST`. Production returned Python 3.10, staging returned 3.12, and the unspecified context returned `REVIEW`. The staging 3.12 claim used ordinary public ingestion. |
| D. Bounded correction | `MODIFY`. For valid Nov 21, known Dec 1 returned Python 3.10 and known Dec 2 returned 3.11. The Nov 23 boundary returned 3.10. The integration test also checked the Nov 19 prefix, the Nov 25 migration and the original evidence. The private fixture wrote through the production transaction and the smoke queried over HTTP. |
| E. Equal-authority contradiction | `DISPUTE`. Query returned `ABSTAIN` with both Python 3.10 and Python 3.11 and no answer. Integration tests verified evidence for both sides. |

All dates in the scenario table are simulated dates in 2026. Separate temporary databases backed the tests. Security checks exercised cookie ownership, cross-session reads and writes, forged authority/time/ownership fields, production Origin checks, streamed body limits and quotas. A SQLite trigger forced an audit insert to fail and the test verified rollback of all affected tables and the logical clock. Concurrent retries returned one result. Concurrent incompatible writes retained both claims and produced abstention.

### Gate and follow-ups

G2 technical evidence is available for review. Review the policy precedence, reproduce the smoke and examine the bounded correction and its evidence before signing off. Local application health remains degraded for uninitialized model services. MiniLM, NLI, model-backed extraction and generation, and Groq connectivity belong to M2. M3 owns dependency impact and graph APIs. Deployment requires safe expired-workspace cleanup and capacity verification. The [decision record](../ARCHITECTURE.md) explains the fixture choices and the [README](../../README.md#reproducibility) gives the reproduction commands.

## 2026-12-02 11:49 UTC · Final G2 correctness audit

Reviewed the T03–T05 contracts against the implementation and working tree on M0 base `ed56f72`. The focused run `python -m pytest -q -k "duplicate_prefers or either_side or without_a_dispute_marker or idempotency_serializes"` first returned exit 1 with two failures and three passes. The first failure showed a definite answer when two incompatible values in an exclusive slot had active state in a deliberately inconsistent temporary database. The second showed that an earlier-sorted quarantined exact match could receive evidence intended for an eligible lineage. Corrected both cases in `app/memory/retrieval.py` and `app/core/arbitration.py`, with shared cardinality in `app/core/claims.py`.

Extended `tests/unit/test_arbitration.py` and `tests/integration/test_memory.py`. A merge on either side of an open dispute retained the original source tiers, evidence at the earlier cutoff, and abstention. Repeating a quarantined claim produced two tier-0 evidence records. Three incompatible incumbents/claims including an explicit trusted update remained disputed. Bounded supersession preserved both supported remainders and their evidence at exact microsecond boundaries. Concurrent replay produced exactly one audit entry and one mutation per unique request. The public fixture endpoint rejected the private correction key with HTTP 422. Public scalar ingestion of that correction produced a tier-0 quarantine. Existing two-session, expiry, origin, foreign-key and rollback tests passed.

| Check | Actual command and result |
|---|---|
| Backend | From `backend/`, `.\.venv\Scripts\python.exe -m pytest -q` exited 0 with 66 passed in 7.25 seconds, including all 7 M0 tests. |
| Live HTTP | `python -m scripts.smoke_m1` exited 0. A returned current 3.12, and 3.10/3.12 for Nov 26 known Nov 27/28. B listed quarantined 3.9 with current 3.10. C returned prod 3.10, staging 3.12 and unspecified `REVIEW`. D returned 3.10/3.11 for Nov 21 known Dec 1/2, then 3.10 at Nov 23. E returned `ABSTAIN` with 3.10 and 3.11. All dates are simulated. The extended smoke verified degraded health, a ready database, uninitialized embedding/NLI and disabled LLM. |
| Python tooling | `python -m ruff check app tests scripts`, `python -m ruff format --check app tests scripts` and `python -m pip check` each exited 0. All 29 Python files passed formatting. |
| Frontend | From `frontend/`, `npm.cmd test -- --run` exited 0 with 5 passed. |
| Git preparation | Inspected 8 modified and 12 new intended paths. `git diff --check` and `git diff --cached --check` exited 0. A separate `git diff --no-index --check` comparison against an empty file checked each new path. Ignore probes covered local configuration, environments, DBs, weights, dependencies, caches and builds. A targeted content/path scan found no credential patterns or excluded artifacts in the candidate. The incidental terminal-output file remains untracked outside the candidate. |

**Human review**. The human reviewed the previous implementation report. Manual reproduction of the final audit and explicit G2 approval remain pending. The [README](../../README.md#reproducibility) gives the single-command smoke and direct HTTP walkthrough. M2 retains the Groq connectivity check. Public deployment requires expired-workspace cleanup and capacity verification. Scenario C used ordinary ingestion for staging 3.12 and scenario D used a private fixture write with HTTP reads.

## 2 Dec 2026 · M3 T08/T09 · G4 technical review

Base 3ed0f853. Codex implemented temporal graph reads, reverse dependency BFS and atomic review propagation. The canonical migration held Service B for review at depth 1 and Job C at depth 2. Their original values and evidence survived. The earlier known-at snapshot had no flags. The [exact requests and responses](M3_SMOKE.txt) include the event, both paths, current/history overlay, historical graph and quarantined conflict. Human G4 review is pending.

Created backend/app/graph/{engine,views}.py, backend/app/schemas/graph.py, backend/scripts/smoke_m3.py, backend/tests/unit/test_graph.py and 08-compliance/M3_SMOKE.txt. Modified backend/app/{api/memory,memory/ingestion,memory/retrieval,schemas/memory}.py, backend/requirements.txt, backend/tests/integration/test_memory.py, README, PROGRESS, DECISIONS and the development, AI usage and traceability logs. NetworkX 3.7 was already installed. No model or dependency downloads.

| Command (backend venv or frontend npm.cmd) | Observed result |
|---|---|
| python -m pytest -q | Exit 0. 94 passed in 18.58 s including concurrent replay, rollback and workspace isolation. |
| python -m pytest -q tests/unit/test_graph.py tests/integration/test_memory.py -k "graph or diamond or correction_preserves or rollback or idempotency_serializes" | Exit 0. 9 passed, 27 deselected. Includes disjoint path intervals, edge recorded cutoffs, limits, correction boundaries and stable shortest paths. |
| python -m pytest -q tests/model_smoke_m2.py -m model_smoke | Exit 0. Four additional real CPU tests passed in 18.58 s, one upstream Torch JIT deprecation warning. |
| python -m scripts.smoke_m1, python -m scripts.smoke_m2, python -m scripts.smoke_m3 | Exit 0 each. Five Uvicorn M1 scenarios, real Ollama/CPU inference and outage fallback, and temporary SQLite/FastAPI M3 exercise. |
| ruff check ., ruff format --check ., python -m pip check | Exit 0 each. Final format check covered 45 files. No broken requirements. |
| npm.cmd test -- --run, npm.cmd run typecheck, npm.cmd run build | Exit 0 each. Six Vitest tests passed and Vite built 18 modules. |
| git diff --check, git diff --cached --check, git diff --no-index --check against /dev/null per intended new file | No whitespace findings. Incidental terminal output excluded. |

Initial regression had 86 passes and two failures. The concurrent migration now needs ten revisions including separate review segments and unaffected prefixes. Unrelated review flags initially blocked a semantic query. Review now applies to the relevant rows after semantic filtering. A later replay test incorrectly used a fresh key and received the expected 409. It now uses the original key.

On the Intel i5-13500H, 21 samples of synthetic branching graphs gave median BFS and path-materialization times of 0.066 ms for 32 nodes/46 edges, 0.368 ms for 128/190 and 2.119 ms for 500/748. These exclude database reads, temporal partitions, writes and HTTP. ADR-014 records complexity, scope and display limits. The seed contains three connected facts; disconnected behavior was tested separately. Groq connectivity, expired-workspace cleanup and capacity verification remain open before public deployment. Preserve structured fallback, honest health reporting and mandatory M4 editable confirmation. M3 remains uncommitted.

### Resource-constrained completion pass · 2 Dec 2026

Reviewed the current M3 diff, ADR-014, Blast Radius contract and G4 traceability. The existing technical results above cover the final implementation. This pass changed handoff records only, so no model inference or regression rerun was needed. G4 awaits actual human reproduction and approval. PROGRESS.md records the base commit, test evidence, review command, outstanding deployment requirements and Git authorization boundary.


G4 VERIFIED · M3 COMPLETE · 2 Dec 2026. The human independently ran the M3 smoke and verified the canonical migration, two unique downstream impacts, dependency paths and historical snapshot, then explicitly approved G4. T08/T09 and R1–R6 evidence are recorded above and in requirements traceability. Retained actual results are 94 offline backend tests, four additional real CPU model tests, six frontend tests and successful M1/M2/M3 smokes and quality checks. This sign-off changes records only; those tests were not rerun. The intended files were checked for credentials, excluded runtime artifacts and whitespace before the authorized commit and push. Preserve Groq verification, expired-workspace cleanup/capacity, accurate model health, structured fallback and mandatory M4 editable review. M4 remains NOT_STARTED.

## 2 Dec 2026 · M4 T10–T12 · G5 technical review

Started from abd8b2dde85af9c8fa24777cc2b16c32d27185a6 with synchronized main and the incidental terminal-output file untracked. Added the React workspace shell and six routes, shared inspector and filters, typed workspace API client, and claim confirmation dialog in frontend/src. The frontend manifest and lockfile pin React Flow, Dagre, Lucide and Geist. Added only the missing evaluation status route in backend/app/api/memory.py. Updated README, progress, ADR-015, AI usage, requirements traceability and third-party notices.

| Check | Result |
|---|---|
| Frontend npm.cmd test -- --run | Exit 0. Nine tests passed, including three new focused workspace API tests for the separate extraction/submission requests, dual time cutoffs and consent header. |
| Frontend npm.cmd run lint, npm.cmd run typecheck, npm.cmd run build | Exit 0 each. The final build split Explorer into a separate chunk. Rolldown emitted a transitive react-compiler-runtime directive warning. |
| Backend venv python -m pytest -q | Exit 0. 94 passed in 22.81 seconds. Ruff lint and format passed. |
| Real Chrome / FastAPI / Ollama smoke | Exit 0. 1440×900, 1280×720 and 390×844 had no page overflow. Graph zoom/fit, node inspection, direct and transitive migration paths, quarantine, the historical change from Python 3.10 to 3.12 across recorded cutoffs, filter preview, cited retrieval, dispute abstention and honest evaluation state passed. Editing and canceling an extraction issued zero ingestion requests. Confirming the reviewed proposal issued one write and the memory remained after reload. Keyboard selection and inspector focus return passed on mobile. |
| Real Chrome / FastAPI with provider disabled | Exit 0. The mobile UI reported degraded health, displayed extraction failure, saved through structured entry and returned a cited deterministic answer when model generation was requested. |

Chrome testing used an isolated temporary workspace database and a cache-only Playwright runner. Initial loopback checks required the test processes to share host access. The first live run exposed that the answer heading's live-region role masked its heading semantics. Moving the role to the wrapper fixed the accessibility issue. Later locator collisions were resolved by scoping the tests to the dialog.

T10–T12 are technically complete. G5 requires human review of the build and real ingestion/graph/query flow. G7 formal accessibility review, M5 benchmarks, Groq connectivity, and M6 expired-workspace cleanup/capacity verification remain pending. The final build warning concerns an upstream dependency directive. No model/provider changes, commit or push.

## 2 Dec 2026 · M5 T13/T14 technical review

M0–M3 and G1–G4 are verified in PROGRESS. M4 remains uncommitted with prior G5 technical evidence and no recorded human approval. M5 adds the seed-42 generator, structured replay, semantic and recency baselines, independent NLI and Ollama evaluation, offline scorer tests, saved JSON/CSV reports, Evaluation view, report endpoint validation and control contrast fixes. No production model, policy or dependency changes.

| Actual validation | Result |
|---|---|
| evaluation.generate_cases --seed 42 | Exit 0. 40 development and 200 held-out cases. |
| evaluation.run_benchmark --split dev --seed 42 --output .cache/m5-dev.json | Exit 0. Semantic 32/64, recency 33/64, MemoryMesh 64/64. |
| evaluation.neural_eval --output artifacts/reports/extraction-test.json | Exit 0 with real local Ollama. 20 probes, 6/12 supported exactly matched, 6/8 correct abstentions and two validation errors. |
| evaluation.run_benchmark --split test --seed 42 --output artifacts/reports/benchmark.json --extraction artifacts/reports/extraction-test.json | Exit 0. 320 questions per system. Semantic 158, recency 165, MemoryMesh 320. Separate real CPU NLI macro F1 0.817 on 30 pairs. |
| Backend pytest and scoped evaluation pytest | Exit 0. 95 backend tests and 3 offline benchmark tests. The semantic ranking unit test uses a labeled similarity double. |
| Opt-in real-model pytest | Exit 0. Four additional real CPU model tests with the upstream Torch JIT deprecation warning. |
| Frontend tests, lint, typecheck, production build | Exit 0. 9 tests. Existing transitive bundler directive warning persisted. |
| Ruff and pip check | Exit 0 for backend and evaluation lint and formatting, and no broken requirements. Initial root Ruff invocation inferred different import groups in unchanged backend files. Running via the documented backend working directory resolved that invocation issue. |
| Live Chrome report, keyboard and isolation | Exit 0. API report equaled the generated file. Keyboard category filter, Escape and focus return worked. Three screenshots and reflow check passed. Unauthenticated report 401 and other workspace's impact 404. |

The structured results are synthetic and receive user-equivalent filters. Recency had zero stale results but chose every new unverified value. The separate NLI cohort missed five neutral pairs. No held-out tuning was performed. The prior M2 extraction observations remain intact. See the [M5 evaluation record](../EVALUATION.md) for denominators, timings, raw artifacts and limitations. G6 and G7 await human review. Groq connectivity and expired-workspace cleanup/capacity remain outstanding before deployment. No commit or push.

## 2 Dec 2026 · Focused M4 polish · G5 review pending

React Flow 13 declared its own light/dark color scheme with a dark background fallback. Explorer now forces light and applies the Precision Light canvas token. Updated node title wrapping, layout and keyboard activation. The audit-backed migration summary precedes the canvas, and the two actual paths link to provenance. Query Lab prioritizes the prompt, offers two fixture examples, groups structured filters and explains cold, unavailable and disabled provider states. Closing the inspector restores focus after the graph remeasures. Add Memory cycles Tab and Shift+Tab within its modal.

Validation used the existing cache-only Chrome runner, real FastAPI and Vite, and an isolated SQLite file. With the OS dark preference, the canvas computed to #f7f8f5 at 1440×900, 1280×720, 390×844 and 720×450 (desktop reflow check). The initial desktop pages fit without vertical scrolling. Service B and Job C titles fit. Chrome verified zoom/fit, visible keyboard focus, node selection, provenance and Escape focus return, empty search recovery, 2 affected / 1 direct / 1 transitive, both paths and the cited historical and current answers. The first browser checks exposed delayed focus restoration and Tab escaping the dialog to browser chrome. Both fixes passed the final runs.

Local Ollama listed llama3.2:3b. API LLM readiness was not_initialized at startup and ready after an actual Query Lab preview. Existing server behavior also reverts to not_initialized after 300 seconds without a successful model request. A separate browser run with the provider disabled verified the explained inactive controls, structured cited answer, modal focus loop and Escape. Sampled contrast ratios were 15.26:1 for node text, 7.13:1 for the focus ring, 3.81:1 for input borders, 6.11:1 for impact labels and 5.02:1 for edge labels. These are focused accessibility checks.

Frontend: 9 tests passed. Lint, typecheck and production build exited 0. The existing transitive bundler directive warning persisted. Backend source and dependency versions for this polish were unchanged. The G5 human review remains pending. Existing benchmark evidence was preserved.

## 2 Dec 2026 · M5 verification after M4 polish

G1–G4 remain recorded as verified. G5 has technical UI evidence and awaits human approval. T13/T14 evidence is intact. Regenerated the split contents in memory from seed 42 and confirmed byte identity for all 40 development and 200 test cases. The held-out dataset and raw-extraction hashes matched the benchmark report. Recounted the CSV to verify each system's 320 observations, correct totals and stale counts.

Re-ran 3 offline benchmark tests, 95 backend tests and 9 frontend tests. Backend and evaluator Ruff checks, pip check, frontend lint, typecheck and build passed. The build retained the existing transitive directive warning. Live Chrome verified the API response matched the saved file, three viewport layouts, reflow, keyboard selection and dialog focus, report authorization and workspace isolation. The previous real MiniLM, DeBERTa and Ollama results and separate four-test real CPU run remain the recorded model evidence. No benchmark inputs, model settings or generated results changed in this verification pass. See [M5 results](../EVALUATION.md). G6 and G7 await human review.


## 2 Dec 2026 · Final development sign-off

The developer manually verified the M4 frontend workflows and M5 evaluation results and approved G5, G6 and G7 subject to the harness. G5 has a production build and real ingestion, graph and query evidence. G6 has the seeded held-out report, baseline methodology and failure counts. G7 has three viewport checks, keyboard use and focus evidence. M4 and M5 are complete.

Retained validation includes 95 backend tests, 3 offline benchmark tests, 4 additional real CPU model tests and 9 frontend tests. No regression rerun was performed for sign-off. On 200 held-out synthetic cases and 320 questions per system, semantic RAG matched 158, the 80% cosine/20% recorded-recency baseline matched 165, and MemoryMesh matched 320 with explicit structured filters. The baselines used the same raw events, MiniLM and recorded-time cutoff. These results characterize the structured policies on this dataset. DeBERTa macro F1 was 0.817 on 30 pairs with five neutral errors. Ollama fully matched 6/12 supported extraction inputs, including two validation errors across the 20-input cohort. The separate M2 limitations remain recorded. [Evaluation methods and results](../EVALUATION.md)

The developer authorized the validated commits and push to origin/main. M6 remains unstarted. Verify Groq connectivity, expired-workspace cleanup and capacity before public deployment. G8 still requires verification of hosted persistence and session isolation.

## 2 Dec 2026 · Public repository organization

Archived 97 original files locally, including the numbered harness, internal planning files and original README. A SHA-256 inventory matched every archived file byte for byte. The public copies retain the AI disclosure, development log, requirement traceability, submission records and smoke transcripts. The only application dependency on the harness was Precision Light CSS. The relocated frontend token file is byte-identical to the original.

Validated a ZIP export of the staged Git tree without the local archive. Reused the installed Python environment and npm dependencies while running source from the export. Backend pytest passed 95 tests, benchmark pytest passed 3 and frontend Vitest passed 9. Backend lint, formatting and pip check passed. Frontend lint, typecheck and production build passed with the existing transitive directive warning. M1 and M3 smokes exited 0. Chrome verified the light canvas tokens under an OS dark preference, migration paths, quarantine, cited deterministic retrieval and the Evaluation screen's exact match to the saved report. Four real screenshots were captured from this local run with model inference disabled. The cleanup reused the recorded M2/M5 real inference and did not rerun those expensive runs.

G1–G7 remain verified. Public hosting remains unverified. M6 must cover Groq connectivity, expired-workspace cleanup, workspace capacity, public inference quota protection, production frontend serving, SQLite persistence and hosted session isolation before G8 approval.

## 2 Dec 2026 · Hybrid language-model routing

Added optional Groq-to-Ollama routing with independent model IDs and readiness. Both routes contribute to the same workspace/IP quota. Requests without explicit cloud consent can use Ollama, and structured entry and deterministic retrieval remain available during model outages. GPT-OSS uses best-effort JSON Schema followed by the existing local validation. Attempt metadata and telemetry record route, model, reason, latency, usage and outcome. No database schema, arbitration, benchmark or deployment changes.

Final validation passed 109 backend tests and 10 frontend tests. Ruff lint and format, pip check, ESLint, TypeScript and production build passed. The build retained the upstream bundler warning. The initial full suite found a test expecting the old exact health response shape. Updated that test to verify the new fields, independent readiness and credential redaction. Groq success and failure branches were checked with offline transport doubles. A real local extraction with an empty Groq credential and no cloud consent used Ollama llama3.2:3b, returned one reviewable proposal and reported Groq unconfigured and Ollama ready. Real Groq connectivity and output quality remain unverified. The repository cleanup already staged for review was kept separate.


## 2 Dec 2026 · Project Journey and fixed provider comparison

Preserved the staged repository cleanup and prior hybrid integration. Added the packaged Project Journey catalog (51 lifecycle source excerpts, eight supported runtime claims, three code-backed dependency edges), isolated resumable workspace selection, a lifecycle evidence panel and a separate Evaluation comparison. No original fixture, model, database schema, arbitration rule or M5 benchmark changed. Unknown valid dates remain unknown; transaction time is actual loading. Broader historical milestones remain documentary records, not fabricated scalar facts. New provider fallback handles cloud evidence failure after repair with one local attempt under the existing deadline and quota. This snapshot and the enhanced provider behavior await human review.

User explicitly consented in chat to sending the fixed sanitized project probes to Groq. Runtime settings reported GROQ_UNCONFIGURED; no actual cloud request ran and model access remains unverified. Real local Ollama completed the fixed 10 extraction and 8 interpretation probes, without fallback or tuning. Results: 8/10 extraction exact, 5/8 interpretation exact, 5/7 deterministic end-to-end answers using the saved model filters. Median request latency 8,180.0 ms. Available reported tokens: 6,179 input / 1,156 output (failed extraction token metadata unavailable). Failures and per-attempt observations are retained in artifacts/reports/project-comparison.json. Original benchmark and extraction-test artifacts matched HEAD after newline normalization.

Commands: backend python -m pytest -q (113 passed, exit 0); python -m pytest -q evaluation/test_benchmark.py (3 passed, exit 0); frontend npm.cmd test -- --run (11 passed), lint, typecheck and build (all exit 0). Backend Ruff check, format --check and pip check passed. Initial new-file lint found import order and long lines, fixed by targeted formatting. The known upstream bundler directive warning remains. Focused tests cover fixed loading, reuse, source evidence, limits, origin, original demo preservation, cross-workspace denial, unknown-history abstention, quarantine and computed impact paths. Actual headless Chrome verified desktop project loading, lifecycle evidence, original and comparison Evaluation data, 390px width and return to the original fixture without JavaScript errors. Browser used disabled neural/LLM services and an isolated local database. Full expensive M5 and CPU-model runs were not repeated.

Git whitespace checks passed for working tree and index. Intended tracked/untracked source paths and credential patterns were checked; ignored environments, model weights, databases and caches remain excluded. Existing staged index exactly matches cleanup tree 03730bab5335d0c3d2341767a4453f9d591537c3. New work remains unstaged. Nothing committed, pushed or deployed. The original local harness remains intact.

Handoff: configure the real Groq credential locally and run the documented consented comparison. Renew review of G3 (provider), G4 (project graph fixture), G5/G7 (workspace/UI) and G6 (new comparison); prior approvals remain historical, not approval of this enhancement. Project-specific historical milestone replay, verified operational provider transition, trusted project mutation replay and narrative retrieval remain unimplemented. Deployment still requires Groq verification, expiry cleanup/capacity, public inference quota protection, production serving, persistence and hosted isolation. M6 remains unstarted.

## 2 Dec 2026 · Explorer graph refinement

Explorer uses circular React Flow nodes, a deterministic force layout capped at 200 iterations, optional one-hop focus, drag positioning and API-backed Blast Radius highlights. Project Journey retains eight graph memories and three dependency edges. Its lifecycle evidence remains available in the documentary panel. No backend changes. Frontend validation passed 14 tests, lint, typecheck and production build. Chrome exercised both workspaces, keyboard inspection, search, fit, migration paths and three viewport sizes. Renewed human UI review is pending.
