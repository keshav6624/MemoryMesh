# MemoryMesh engineering harness

SNH-AI-03 | solo implementation | 36-hour target | specification v1.0 | 2 December 2026.

## Run the M0 foundation on Windows

Use Python 3.12 and Node.js 22.13+ on the 22.x line, or Node.js 24+. The verified environment used Python 3.12.10 and Node.js 26.12.1. Run these commands from the repository root in two PowerShell terminals.

Backend terminal

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Set-Location backend
python -m venv .venv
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
