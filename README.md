# MemoryMesh engineering harness

SNH-AI-03 | solo implementation | 36-hour target | specification v1.0 | 2 December 2026.

## Run the M0 foundation on Windows

Use Python 3.12 and Node.js 22.13+ on the 22.x line, or Node.js 24+. The verified environment used Python 3.12.10 and Node.js 26.12.1. Run these commands from the repository root in two PowerShell terminals.

Backend terminal

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0+cpu
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend terminal

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --strictPort
```

Open [the local workspace](http://127.0.0.1:5173/) and select **Open demo workspace**. The screen shows live database and model integration status, the fixture identifier, the simulated workspace time and the real session expiry. Refresh and open again in the same browser to resume the workspace. A separate browser profile gets its own fixture. Direct API checks can run from a third terminal.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod http://127.0.0.1:8000/api/session -Method Post -SessionVariable memoryMeshSession
Invoke-RestMethod http://127.0.0.1:8000/api/session -Method Post -WebSession $memoryMeshSession
```

Expect HTTP 200 with `db=ready` and `status=degraded`. M0 configures provider selection and the in-app model services are pending. Both session calls return the same workspace ID. The backend loads `.env` from the repository root, and relative `DB_PATH` values resolve from that root. The default database is `data/memorymesh.db`. Runtime-only installs can use `backend/requirements.txt`.

From `backend/`, run `python -m pytest -q`, `python -m ruff check app tests`, and `python -m ruff format --check app tests` with the virtual environment executable. From `frontend/`, run `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run build`, and `npm.cmd test -- --run`. See the [development log](08-compliance/DEVELOPMENT_LOG.md) for observed outcomes and [progress](PROGRESS.md) for milestone status.

## Reproduce M1 on Windows

From the repository root, the following commands run the backend suite and five scenarios in isolated temporary databases. The smoke starts its own Uvicorn server on a free loopback port. It checks trusted migration, quarantine, context, bounded correction and dispute.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.smoke_m1
```

For the shortest human G2 check, run the smoke command alone from `backend/`. Inspect A for current Python 3.12 and the Nov 26 historical result changing from 3.10 to 3.12 across knowledge cutoffs. Inspect B for quarantined 3.9 with current 3.10 in its fresh workspace. Inspect E for `ABSTAIN` with 3.10 and 3.11. The script exits with an error if any expected result is missing.

To inspect a single migration, start the backend using the M0 instructions above. Run these commands in another PowerShell terminal. The session cookie selects the workspace. The event advances its simulated clock to Nov 28.

```powershell
$api = 'http://127.0.0.1:8000/api'
Invoke-RestMethod "$api/session" -Method Post -SessionVariable mm
$migration = '{"event_key":"verified_migration","idempotency_key":"review-migration"}'
Invoke-RestMethod "$api/demo/event" -Method Post -WebSession $mm -ContentType application/json -Body $migration
foreach ($cutoff in '2026-11-27', '2026-11-28') {
    $body = @{filters=@{entity='Server A';predicate='uses_runtime';context='prod';valid_at='2026-11-26';known_at=$cutoff}} | ConvertTo-Json
    $result = Invoke-RestMethod "$api/query" -Method Post -WebSession $mm -ContentType application/json -Body $body
    $result | Select-Object status,answer,cited_revision_ids
    Invoke-RestMethod "$api/memories/$($result.cited_revision_ids[0])" -WebSession $mm
}
```

The Nov 27 cutoff returns Python 3.10. The Nov 28 cutoff returns Python 3.12, with the cited revision and the simulated source quote. The bounded correction in the smoke uses the server-owned fixture transaction and reads the result over HTTP. The four public demo events and structured input shapes are documented in the [API contract](03-engineering/API.md).

## Run M2 locally on Windows

Use the existing backend virtual environment or the setup above. From `backend/`, download the pinned model assets once. They live under the ignored repository `models/` directory. Start Ollama on loopback with `llama3.2:3b` installed. The two smoke scripts call the actual models with synthetic inputs. The application smoke uses temporary SQLite and the FastAPI application through its ASGI transport.

```powershell
.\.venv\Scripts\python.exe -m scripts.download_models
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -q tests/model_smoke_m2.py -m model_smoke
.\.venv\Scripts\python.exe -m scripts.smoke_m2
.\.venv\Scripts\python.exe -m scripts.smoke_m2_cases
.\.venv\Scripts\python.exe -m scripts.smoke_m2_cases --set independent
```

For interactive use, start Uvicorn as above and open its local `/docs`. Create a session, then submit `{"text":"Server A uses Python 3.9 in prod from 2026-11-30."}` to `POST /api/memories/extract`. Inspect the exact quote, predicate, scope and dates. Send a confirmed proposal, its original `input_text` and a new `idempotency_key` to the existing ingestion endpoint. Public inputs use tier 0. Use `verified_migration` through the demo endpoint for a trusted simulated change.

A question-only `POST /api/query` returns a filter preview. Inspect `proposed_filters`, edit as needed and resubmit them in `filters` with the question. Set `generate` to true for a citation-checked answer. Disputes still abstain. All three components start cold and report readiness after inference. If Ollama is unreachable, structured filters and deterministic answers remain available. Set `NEURAL_ENABLED=false` for exact-only candidate matching.

For Groq, configure `LLM_PROVIDER=groq`, a server-side `GROQ_API_KEY` and an account-available `LLM_MODEL`. Cloud inference requires the request header `X-MM-Cloud-Consent: true`. The adapter checks model availability and validates JSON responses. Groq connectivity awaits an approved credential. See the [local demonstration](08-compliance/M2_SMOKE.txt) and [ten extraction probes](08-compliance/M2_EXTRACTION.txt).

**Shortest G3 human check.** With the models already installed and Ollama running on loopback, run `.\.venv\Scripts\python.exe -m scripts.smoke_m2` from `backend/`. Inspect the 384-dimensional embedding scores and three NLI relations. Follow the quoted public claim into quarantine, then compare current Python 3.12 with historical Python 3.10. Check the dispute returns `ABSTAIN` and the deliberate provider outage returns HTTP 503 followed by a cited deterministic historical answer. The smoke uses temporary storage. Review the [original cohort rerun](08-compliance/M2_EXTRACTION_REVIEW.txt) and [independent cases](08-compliance/M2_INDEPENDENT.txt) for the extraction limitations before signing off.

An empty proposal list means the extractor found no supported fact. An invalid proposal or a provider error can also require manual input. In either case, use `POST /api/memories/ingest` with the original text, a reviewed structured claim and an idempotency key. This path works during a provider outage. The server assigns public source authority.

## Reproduce M3 on Windows

From `backend/`, run `.\.venv\Scripts\python.exe -m scripts.smoke_m3`. It opens a fresh canonical fixture through FastAPI in a temporary SQLite database. The output includes each API request and response and then three local synthetic BFS timings. Compare the migration event's two affected IDs with Service B and Job C in the initial graph. The history overlay shows the old Server A lineage. The earlier recorded snapshot retains Python 3.10 and neither dependent needs review at that cutoff. [Observed transcript](08-compliance/M3_SMOKE.txt)

For interactive inspection, create a session via local Swagger, request `GET /api/graph`, submit the verified migration, then request `GET /api/impact/{fact_id}` using the **original** Server A fact ID. Stored arrows run from dependent to prerequisite. Each impact path runs from prerequisite to dependent. `GET /api/conflicts` lists stored conflict events filtered by state. Graph reads work with the LLM disabled.

## Reproduce M4 on Windows

Start the backend and `npm.cmd run dev` in separate terminals as described above. Open [the local workspace](http://127.0.0.1:5173/) in a fresh browser context to start from the untouched simulated fixture.

1. In Explorer, select Server A to inspect the source. Try the trusted migration and look for one direct path to Service B and one transitive path to Job C.
2. Try the untrusted contradiction and compare evidence and source tiers in Conflicts. In Timeline, compare valid Nov 26 known Nov 27 and known Nov 28, using 2026 dates.
3. Open Add memory. Extract a supported statement, edit one proposal and cancel. Repeat and select **Confirm and save claim** only after reviewing the fields and exact quote. With the provider disabled, use structured entry to complete the same flow.
4. In Query Lab, enter Server A and prod for a cited structured answer. With Ollama available, preview a natural-language interpretation before confirming its filters. Evaluation shows its recorded run status.

## Reproduce M5 on Windows

From the repository root, run the following with the existing CPU model files and Ollama on loopback. The Ollama command runs the separate raw-text probes and respects the configured request limit. The structured benchmark uses the pinned CPU models and a disposable SQLite database.

```powershell
$env:PYTHONPATH = 'backend'
.\backend\.venv\Scripts\python.exe -m evaluation.generate_cases --seed 42
.\backend\.venv\Scripts\python.exe -m evaluation.neural_eval --output artifacts/reports/extraction-test.json
.\backend\.venv\Scripts\python.exe -m evaluation.run_benchmark --split test --seed 42 --output artifacts/reports/benchmark.json --extraction artifacts/reports/extraction-test.json
```

Open **Evaluation** in the local workspace to inspect the saved run. Select a category to change the comparison and inspect the per-query CSV for individual outcomes. [Evaluation protocol and results](06-quality/M5_RESULTS.md)

## Engineering harness

This is a development specification, not completed software or measured experimental evidence. Extract the contents at the repository root. Start with [START_HERE](START_HERE.md), then [AGENTS](AGENTS.md). Use the implementation milestones in [MASTER_PLAN](MASTER_PLAN.md) and update [PROGRESS](PROGRESS.md) after each gate. The actual application belongs in `backend/`, `frontend/`, `evaluation/`, `datasets/` and `artifacts/` beside these specifications.

| Section | Canonical contracts |
|---|---|
| 01-product | PRD, acceptance criteria, user workflows |
| 02-design | UI, screen specs, CSS tokens and visual review |
| 03-engineering | Architecture, database, data models, API, security |
| 04-intelligence | AI pipeline, prompts, arbitration, time and dependency logic |
| 05-development | 36-hour plan, tasks, recovery |
| 06-quality | tests, benchmarks, dataset, quality gates |
| 07-deployment | local/cloud configurations and hosting |
| 08-compliance | official links, evidence mapping and disclosures |
| 09-recruitment | pitch, presentation, interview |
| 10-agent-prompts | bounded prompts for sequential implementation |

Authority: official participant instructions override this harness. API.md defines HTTP shapes; DATABASE.md defines persistence; EVIDENCE_ARBITRATION.md defines mutation precedence; DESIGN_SYSTEM.md and design-tokens.css define visual values. DECISIONS.md records approved changes. No spec can override the rules or honest reporting. All implementation gates are initially unpassed. Do not publish personal registration details in the repo. Public hosting is a strategic goal, not a separate required form field.

Bundle also includes `.gitignore`, `.env.example` (configuration contract, no secrets) and `MANIFEST.json` (file integrity). Verify actual provider/model IDs, licenses, budget, private event instructions and exact deadline before submission.
