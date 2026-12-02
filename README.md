# MemoryMesh

Conflict-aware, bitemporal memory infrastructure for AI assistants. MemoryMesh detects competing claims, preserves what was known at earlier points in time, and shows which downstream memories need review after a change.

Built as a solo project for SpectoV SNH-AI-03.

## What you can do

- **Memory Blast Radius** shows direct and transitive dependencies and the shortest path to each affected memory. Downstream records keep their values and evidence and are flagged for review.
- **Contradiction Court** compares evidence and source authority, with quarantine for lower-authority contradictions and abstention when a dispute is unresolved.
- **Memory Time Machine** lets you query when a claim applied and when the workspace knew it.
- **Query Lab** combines contextual filters, semantic ranking and revision citations. Natural-language extraction produces editable proposals for explicit human confirmation. Structured entry and retrieval work during a provider outage.

## Application showcase

[![Explorer after the trusted migration](docs/screenshots/explorer.png)](docs/screenshots/explorer.png)

Captured locally with the model provider disabled. The migration and dependency paths came from the running API.

[Contradiction Court](docs/screenshots/conflicts.png) · [Query Lab](docs/screenshots/query-lab.png) · [Evaluation](docs/screenshots/evaluation.png)

## Architecture

```mermaid
flowchart LR
    UI["React workspace"] --> API["FastAPI"]
    API --> AI["Ollama or Groq · editable proposals"]
    AI --> UI
    API --> Engine["Deterministic arbitration and retrieval"]
    NLP["MiniLM similarity · DeBERTa NLI"] --> Engine
    Engine <--> DB["SQLite · revisions, evidence and edges"]
    DB --> Graph["NetworkX · dependency impact"]
    Graph --> API
```

Models propose interpretations and provide similarity and NLI signals. The engine validates evidence, assigns source authority and commits changes under deterministic rules. The stack includes React, TypeScript, Vite, React Flow, Dagre, FastAPI, SQLAlchemy, SQLite, NetworkX and CPU PyTorch. [Architecture and API](docs/ARCHITECTURE.md)

## Evaluation

The seed-42 run used 40 development cases and 200 held-out synthetic cases with 320 questions per system.

| System | Correct | Historical | Stale answers |
|---|---:|---:|---:|
| Semantic RAG | 158/320 | 63/90 | 50 |
| Semantic + recency | 165/320 | 60/90 | 0 |
| MemoryMesh | 320/320 | 90/90 | 0 |

MemoryMesh matched 424/424 expected arbitration actions, 290/290 provenance checks, 70/70 correct abstentions and all 6 nonempty Blast Radius cases. Uncached retrieval measured 66.3 ms median and 174.5 ms p95 on the Windows test laptop. These structured cases supplied explicit filters and persisted conflict state to MemoryMesh. Both baselines ranked the same raw candidates by similarity or similarity plus recency. In separate model evaluations, DeBERTa reached 0.817 macro F1 on 30 pairs and Ollama fully matched 6/12 supported extraction inputs. Review extracted claims against their evidence before saving. [Methodology, failures and limitations](docs/EVALUATION.md) · [Saved run](artifacts/reports/benchmark.json)

## Getting started

Verified on Windows with Python 3.12.10 and Node.js 26.12.1. Use Node.js 22.13+ on the 22.x line or Node.js 24+. Run these commands from the repository root in two PowerShell terminals.

**Backend**

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0+cpu
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m scripts.download_models
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For local language-model features, start Ollama on loopback with `llama3.2:3b` installed (`ollama pull llama3.2:3b` if needed). Set `LLM_PROVIDER=disabled` in the root `.env` to use structured entry and query without Ollama. The CPU model downloader installs the pinned embedding and NLI weights. To use exact filtering without those weights, set `NEURAL_ENABLED=false` and skip the downloader. The health panel reports component availability. Server-side provider configuration is documented in [.env.example](.env.example).

**Groq with optional local fallback**

Set these values in your existing root `.env`. Enter your actual Groq key in that file only, then restart the backend.

```dotenv
LLM_PROVIDER=groq
LLM_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=
LLM_FALLBACK_ENABLED=true
LLM_FALLBACK_PROVIDER=ollama
LLM_FALLBACK_MODEL=llama3.2:3b
OLLAMA_BASE_URL=http://127.0.0.1:11434
```

In **Query Lab**, load **Current production runtime**. Leave cloud consent unchecked and preview the interpretation to test Ollama. Enable cloud consent and preview again to test Groq. The preview lists the provider and model actually used. A fallback response lists its reason. **Add memory** follows the same consent rule and returns an editable proposal for explicit review. Run structured filters or structured entry if both model routes are unavailable.

Set `LLM_FALLBACK_ENABLED=false` for Groq-only operation, including hosts that have no local Ollama. Set `LLM_PROVIDER=ollama` and `LLM_MODEL=llama3.2:3b` for local-only operation.

**Frontend**

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --strictPort
```

Open the [local workspace](http://127.0.0.1:5173/). In a fresh browser context, select **Try trusted migration** in Explorer. Inspect the two affected paths, then try the untrusted contradiction. In Timeline, compare valid time 2026-11-26 with known time 2026-11-27 and 2026-11-28.

## Reproducibility

Run from the repository root after installing dependencies. The M2 smoke requires local Ollama and the downloaded CPU weights.

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -q tests/model_smoke_m2.py -m model_smoke
.\.venv\Scripts\python.exe -m scripts.smoke_m1
.\.venv\Scripts\python.exe -m scripts.smoke_m2
.\.venv\Scripts\python.exe -m scripts.smoke_m3
Pop-Location
Push-Location frontend
npm.cmd test -- --run
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
Pop-Location
```

The [evaluation guide](docs/EVALUATION.md#reproduce-the-benchmark) has the fixture generation, model evaluation and benchmark commands.

## Repository

```text
backend/           FastAPI, schemas, engine, models, tests and smokes
frontend/          React workspace and Precision Light design tokens
datasets/          Seeded development and held-out fixtures
evaluation/        Dataset generator, baselines and benchmark runner
artifacts/reports/ Recorded results, CSV observations and screenshots
docs/              Architecture, evaluation, screenshots and compliance
```

## Project Journey and provider comparison

Open the health/status menu in the top bar and choose **Open Project Journey**. This opens a separate, resumable workspace; **Open infrastructure demo** returns to the original fixture. The lifecycle evidence panel provides 51 sourced records across inception, planning, M0–M5, repository cleanup, hybrid integration and pending M6–M8. Eight supported runtime claims and three real code-dependency edges appear in Explorer and Memories. This is a curated snapshot, not unrestricted narrative retrieval. Valid dates are unknown; recording time is the actual load time.

In Query Lab use entity `Provider routing`, predicate `uses_runtime`, context `global`. In Explorer select that component to inspect three downstream impacts (two direct and one transitive), computed by the existing graph service. A hypothetical lower-authority runtime contradiction is quarantined. A known-at cutoff before workspace loading correctly abstains; it does **not** reconstruct historical milestones. Those remain documentary evidence. No operational Ollama-to-Groq transition is claimed without live Groq verification.

The tracked [dataset](backend/app/database/project_journey.json) embeds sanitized source excerpts, including historical harness excerpts, so runtime never reads the ignored archive. For future verified events, edit this catalog with exact evidence and a portable source reference, review the scalar mapping, increment the fixture version for a new snapshot, and test before release. Existing workspaces stay unchanged. Use reviewed ordinary ingestion for subsequent untrusted claims. There is no automatic Git ingestion or public trust-setting API.

The example configuration now selects Groq `openai/gpt-oss-20b` with optional local `llama3.2:3b` fallback. Edit your existing ignored root `.env` locally, preserving unrelated settings; enter your own `GROQ_API_KEY`. Never paste it into chat or commit it. Restart the backend after setting `LLM_PROVIDER=groq`, `LLM_MODEL=openai/gpt-oss-20b`, `LLM_FALLBACK_ENABLED=true`, `LLM_FALLBACK_PROVIDER=ollama`, `LLM_FALLBACK_MODEL=llama3.2:3b`, and `OLLAMA_BASE_URL=http://127.0.0.1:11434`. Hosted Groq-only operation uses `LLM_FALLBACK_ENABLED=false`. Original Ollama-only and disabled configurations remain supported.

Without cloud consent, preview uses the enabled local fallback. With consent, it attempts Groq first. After a failed cloud evidence repair, one local attempt still shares the original deadline and inference quota. All proposals require separate review and confirmation. Structured input and deterministic queries remain available during total provider outage.

The separate fixed comparison appears below the original Evaluation report. To reproduce from the repository root (the cloud flag expressly consents to sending the fixed sanitized inputs):

```powershell
$env:PYTHONPATH = 'backend'
.\backend\.venv\Scripts\python.exe -m evaluation.project_comparison --provider ollama
.\backend\.venv\Scripts\python.exe -m evaluation.project_comparison --provider groq --cloud-consent
```

Each command replaces only that provider's new comparison entry. Archive it first if retaining multiple runs. Fallback is disabled for fair attribution. Groq is currently `not_run` because runtime configuration had no credential; model access remains unverified. See [actual results and limitations](docs/EVALUATION.md#project-provider-comparison).

## Hosting and disclosure

Local execution is verified. Public deployment and Groq connectivity remain unverified. Before hosting, verify expired-workspace cleanup, capacity, public inference quota protection, production frontend serving, persistent SQLite and session isolation under G8. [Development record](docs/compliance/DEVELOPMENT_LOG.md)

ChatGPT assisted with planning and Codex assisted with implementation, testing and documentation. MiniLM, DeBERTa and Llama 3.2 are third-party models. The developer independently verified the core workflows and evaluation results. [AI usage](docs/compliance/AI_USAGE.md) · [Third-party notices](docs/compliance/THIRD_PARTY_NOTICES.md)
