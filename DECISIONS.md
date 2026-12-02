# Architecture decision records

G2 human approval on 2 Dec 2026 confirms ADR-012 and its audit clarification.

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

## ADR-012 · Structured memory writes and historical retrieval · 2026-12-02

- **Authority and API**. Public structured writes enter at tier 0. The four enumerated demo keys select immutable server-defined proposals, provenance and simulated recording dates. The bounded correction needed for scenario D has no public key. Tests and the loopback smoke invoke the same fixture transaction internally. The official staging fixture remains Python 3.10. Scenario C supplies Python 3.12 through ordinary structured ingestion in a fresh staging slot.
- **Validation boundary**. Malformed claims, invalid intervals, unknown predicates and absent quotes return 422 before writing. A well-formed `depends_on` proposal belongs to the edge workflow. Sending it to scalar ingestion records a `REJECT` event and evidence without creating a fact.
- **Transaction choice**. A SQLite `BEGIN IMMEDIATE` serializes replay checks, candidate reads, policy, evidence, revision splits, relationships, conflicts, audit and clock updates. This avoids a second writer deciding against stale incumbents. Reads explicitly begin a snapshot. The single-worker prototype trades write parallelism for consistent, replayable decisions. Existing schema v1 and dependency locks suffice.
- **Revision identity**. A migration creates a new fact lineage. A bounded correction retains the original lineage and preserves evidence on the unaffected pieces. An evidence merge creates a revision so earlier snapshots retain their original evidence. Fact-level `SUPERSEDES` and `CONTRADICTS` relationships retain incoming evidence and temporal bounds. Dependency traversal belongs to M3.
- **Retrieval and limits**. The workspace clock supplies omitted dates. Queries trace both cutoffs, resolve exact structured filters and rank eligible evidence by source tier and stable ID. They return up to five cited revisions with one supporting quote each. Detail provides original evidence and the audit trail. M1 bounds request bodies at 16 KiB, lists at 100 rows, new events at four times the configured fact limit and merged evidence at 64 links per revision. Replay lookup precedes quota checks. Semantic ranking, model interpretation and generation await M2.
- **Review**. The policy, API, isolation and temporal tests and five-scenario smoke passed. Human acceptance of G2 is pending. See the [development log](08-compliance/DEVELOPMENT_LOG.md).

### G2 audit clarification · 2026-12-02

An exact claim can match an old quarantine and a later eligible revision. Route new evidence to the eligible revision first and use the revision ID as a stable tie-break. A merge copies the selected state and original evidence links. Each source retains its server-assigned authority, and an existing dispute remains open.

After applying both temporal filters and excluding quarantine, retrieval checks each exclusive entity/predicate/context slot for multiple normalized values before ranking and limiting results. Either an explicit dispute or incompatible visible values requires abstention. Ingestion and retrieval share the same multivalued predicate definition. The public fixture catalog and the Scenario C/D choices above continue to apply. Both audit regressions were reproduced and retested. Human G2 approval is pending.
