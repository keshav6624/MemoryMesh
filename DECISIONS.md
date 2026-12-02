# Architecture decision records

| ADR | Accepted design decision | Reason / rejected alternative |
|---|---|---|
| 001 | React Vite + FastAPI, one production origin | Polished graph UI; no SSR/Streamlit |
| 002 | SQLite WAL + SQLAlchemy, one worker | Simple durable prototype; no Neo4j |
| 003 | NetworkX derived from persisted typed edges | BFS impact; no GNN training |
| 004 | Valid time + transaction time | Late correction and historical replay |
| 005 | Source trust policy + NLI + structured facts | No LLM-authorized mutations |
| 006 | Ollama local; Groq remote; template fallback | Laptop independent, model replaceable |
| 007 | Precision Light; graph-first | Product identity, not generic dashboard |
| 008 | Session cookie, isolated synthetic workspaces | Public demo without account system |
| 009 | Actual held-out comparisons | Honest evidence; no fabricated results |
| 010 | 36-hour target, mandatory outputs first | Solo feasibility |

New ADR format: ID, date, context, alternatives, choice, consequences, changed contracts, tests, approval. Decisions are provisional until tested; do not silently change endpoint paths, semantics, threshold values or storage strategy. If model/provider no longer available, select alternative only after validating schema, license, latency and recording actual model ID.

## ADR-011 · M0 schema and demo session setup · 2026-12-02

- **Context and alternatives** — An empty checkout needs a repeatable schema bootstrap and stable workspace ownership. Unversioned table creation would leave later schema upgrades ambiguous. Reclaiming expired workspaces at bootstrap would delete retained demo records.
- **Choice** — Apply schema version 1 with SQLite `user_version` and an explicit `BEGIN IMMEDIATE`. Store UTC epoch microseconds. Resolve `.env` and relative `DB_PATH` from the repository root. Create the workspace and the server-owned `infrastructure-v1` fixture in one transaction. The session stores a SHA-256 token hash and refreshes idle expiry on bootstrap. The seed begins on simulated Nov 1 UTC with one microsecond between ordered audit events. Each event separately records when the server seeded it.
- **Consequences** — Reject unknown schema versions on startup. The configurable `MAX_WORKSPACES` default of 100 counts all retained workspaces, including expired ones. At capacity, creation returns 429 and existing valid sessions can resume. Before public deployment, implement and verify expired demo workspace cleanup under an explicit retention policy that protects active workspaces and evaluation data. The three-fact seed requires `MAX_WORKSPACE_FACTS` to be at least three.
- **Contract details** — Use `/api/health` per the canonical API contract. Local Vite proxies `/api` to FastAPI. Production session bootstrap requires the configured HTTPS `APP_ORIGIN` and issues a Secure cookie. M0 validates `LLM_PROVIDER=ollama|groq|disabled` and reports actual integration readiness. Model requests belong to M2.
- **M2 follow-up** — Use approved credentials to verify Groq connectivity and structured-output support for the configured model. Record the actual result before reporting Groq readiness.
- **Tests and review** — Schema initialization, restart, expiry, workspace isolation, rollback, and production origin handling passed locally. The human confirmed G1 verification on 2 Dec 2026. See the [development log](08-compliance/DEVELOPMENT_LOG.md).
