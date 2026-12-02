# Chronological development log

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
- Human gate verification and commit are pending. Reproduce from the [Windows run instructions](../README.md#run-the-m0-foundation-on-windows), then review the working tree before M1.

## 2026-12-02 07:52 UTC · M0 G1 sign-off

Reviewed the staged foundation against T01, T02, and the G1 evidence requirements. Application files matched the index during validation. The human confirmed diff review, local health and session reproduction, and review of the test results.

| Check | Evidence |
|---|---|
| Repository | `git status --short --branch --untracked-files=all`, `git diff --cached --check`, and `git check-ignore -v` verified the candidate and local artifact exclusions. The cached whitespace check exited 0. Windows LF-to-CRLF notices were informational. The sample key is blank. The staged file `tatus --short --untracked-files=all` held Git warning and summary output and was removed from the index with `git restore --staged`. The file was preserved locally. |
| T01 live health | Uvicorn started on loopback with a temporary database. HTTP 200 confirmed `db=ready`, `status=degraded`, `mode=ollama`, and `not_initialized` for embedding, NLI, and LLM. The smoke exited 0. The previous direct Ollama inference result remains recorded above. |
| T02 schema, seed, and session | With the backend virtual environment, `python -m pytest -q` passed 7 tests and exited 0. The live smoke also verified cookie reuse, a separate workspace for the second client, and a simulated fixture. |
| Quality | Backend `python -m ruff check app tests`, `python -m ruff format --check app tests`, and `python -m pip check` exited 0. Frontend `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run build`, and `npm.cmd test -- --run` exited 0. Vitest passed 5 tests. |

M0 G1 verification is complete. M2 tracks Groq connectivity on approved credentials. The hosting gate requires verified expired-workspace cleanup before public deployment. M1 has not started.
