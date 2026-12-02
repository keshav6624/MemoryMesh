# Architecture decision records

## ADR-016 · M5 benchmark and report integration

Generate labeled development and test streams from seeded, authored scenario rules. Replay the test stream in an isolated SQLite workspace per case, through production fixture ingestion and retrieval. The baselines rank the same raw events at the same known-at cutoff using MiniLM cosine, with the second baseline adding the harness's fixed 20% recency term. MemoryMesh receives explicit user filters and runs the existing structured engine. Test labels are scorer inputs only. Evaluate DeBERTa and raw Ollama extraction in separate cohorts. Report retrieval timings and extraction/model telemetry separately.

Persist reports outside the workspace database. The session-scoped Evaluation endpoint reads the generated held-out report from one fixed path. It returns `not_run` when absent and an explicit error if unreadable. Report metadata identifies the committed base, working-tree status and dataset hash. No benchmark execution is exposed over HTTP.

## ADR-015 · M4 workspace and API integration

Use the existing React/Vite foundation with self-hosted Geist, Lucide, React Flow and Dagre. Native controls and dialog use Precision Light tokens. Navigation uses browser history and data hooks key requests to the selected view, snapshot and mutation version. The server session cookie owns workspace selection.

An extraction response opens editable proposals. Each confirmation sends one reviewed claim, the original evidence and an idempotency key. Cancel closes the form without calling ingestion. Query Lab uses the same preview-then-confirm interaction for proposed filters. Display mutation impact from the audit response and use the impact endpoint to inspect a selected prerequisite.

The API contract listed evaluation before the backend exposed it. Added the workspace-scoped `GET /api/evaluation` response with `status: not_run`. Evaluation metrics and report persistence belong to M5.

## ADR-014 · Temporal dependency projection and review · M3

SQLite schema v1 already persists dependency edges between stable fact IDs, edge evidence and both time axes. NetworkX 3.7 was present in the venv and is now pinned directly. Rebuild workspace-scoped projections inside the existing read transaction. The graph uses stored edge direction. Counters and BFS paths use the reverse of DEPENDS_ON and DERIVED_FROM only, within an identical normalized context. Duplicate edges remain inspectable as evidence and collapse to one traversal arc. The public scalar API continues rejecting dependency creation. The seeded fixture supplies the dependency claims.

On SUPERSEDE, MODIFY or DISPUTE inspect old prerequisite revisions just before the new transaction timestamp. Partition the affected valid-time window at revision and edge boundaries. Within each constant slice run multi-source BFS using sorted roots and successors. Only simultaneous paths can propagate. Coalesce adjacent review windows per revision. Close and copy the old revision with the same value and evidence, preserving unflagged remainders. Record unique impacted IDs and one shortest witness per ID on the triggering event; its interval describes when that path was observed. Subsequent equivalent evidence does not clear a flag. Supersession leaves dependencies attached to the prior lineage. Correction retains lineage. No inferred rewiring or public graph mutation route.

Current graph nodes are fact identities with the selected revision ID; entity groups are derived from persisted names. The optional history overlay adds the latest expired revision for otherwise absent lineages as known at the cutoff. Memory detail provides complete revision history. GET impact computes connectivity at its requested snapshot. Event impact is the immutable mutation-time result. The graph caps displayed fact nodes at 200 (or configured limit), entity groups at one per displayed fact, and edges at four times the fact limit. Impact display truncation preserves the true total. Traversal uses workspace quotas rather than an arbitrary depth cutoff.

BFS visits reachable vertices and edges once, O(V+E) before deterministic neighbor sorting and path output. Sorting adds up to O(E log V); materializing all witnesses costs O(P) where P is their combined length, quadratic on a long chain. Space is O(V+E+P). Mutation cost repeats projection and traversal per distinct valid-time slice and includes database version writes. No cache, schema migration or invented retrospective audit for pre-M3 events.

**G3 sign-off, 2 Dec 2026.** Retain the two-request contract. Extract returns an editable preview and can record inference telemetry. Only a separately submitted claim, original text and idempotency key enter the deterministic public ingestion transaction. The server validates the request and evidence and assigns tier 0. The API cannot attest that a person inspected a client submission. M4 T11 must require an explicit user action after editable review. Structured ingestion stays available during outages.

## ADR-013 · M2 neural inference and provider boundaries · 2026-12-02

Use pinned Hugging Face safetensors and tokenizers with CPU Transformers and four Torch threads. MiniLM uses masked mean pooling and L2 normalization. DeBERTa uses its own configuration labels and softmax in both directions. Keep bounded model-specific vector and pair caches per application process. Weights download explicitly before offline use. Model loading is lazy.

Ingestion takes a workspace-scoped candidate snapshot, performs inference outside the write lock, and rechecks the event time inside the M1 transaction. If another mutation intervened it discards the stale scores. Arbitration still reads all exact candidates. Up to eight comparisons carry revision IDs, both direction scores, similarity and model revision. A high contradiction score on a same-entity semantic neighbor can request review. Only the existing deterministic policy writes claims and assigns authority.

Provider calls serialize per application. The selected server configuration, consent and rate limits govern cloud use. Extraction returns proposals for confirmation. Question interpretation returns a preview and anchors explicit entity/environment mentions to eligible workspace data. Generation accepts cited evidence lines or a single cited value. Invalid citations or unsupported generated prose return the deterministic answer. Metadata telemetry stores timings, model identity and available token counts. Test doubles run separately from recorded real-model probes. Human review of G3 is pending.

G2 human approval on 2 Dec 2026 confirms ADR-012 and its audit clarification.

### Extraction reliability review · 2 Dec 2026

Keep the compact first pass and its bounded Pydantic response. The baseline model sometimes emitted a valid empty list for an explicit runtime fact. Replacing the first pass with examples also made the small model attempt unsupported claims. One additional schema-constrained inference is allowed for an invalid grounded proposal or an empty list with an explicit statement cue. Cues only select a retry. The repair uses different illustrative sentences and requires explicit intent and nullable dates. Relative-day lookup uses the server's workspace clock. Both attempts share a deadline and each consumes an inference quota slot. Transport failures and malformed provider envelopes return errors. Telemetry distinguishes a schema failure from a transport failure.

Apply the same evidence, role, date and authority boundaries to both passes. Explicit date bounds, simple subject/runtime inversions and ambiguous speculative wording can cause rejection. A failed batch yields no confirmed claim. Exact substrings alone cannot establish that a predicate or interpretation is correct, so all proposals still require confirmation. Structured entry remains available. T06 and T07 use the G3 evidence defined in `06-quality/QUALITY_GATES.md`; an approved Groq credential and live account/model check remain necessary before any claim of hosted readiness.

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


G4 human sign-off · 2 Dec 2026. The developer independently verified the M3 smoke and approved ADR-014 and the G4 evidence. The one-revision historical overlay, unchanged pre-M3 audit records and small synthetic performance measurements remain disclosed limitations. Groq connectivity and M6 cleanup/capacity verification remain outstanding before deployment.


**G5–G7 sign-off, 2 Dec 2026.** The developer approved M4 and M5 after manually verifying the workflows and evaluation results. Preserve the distinction between structured synthetic results and model extraction, as well as the reporting limits in ADR-016. Hosted provider verification, expiry cleanup and capacity remain deployment work.
