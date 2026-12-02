# MemoryMesh architecture

The fixed Project Journey snapshot is packaged with the backend. Separate server-issued cookies retain project and infrastructure workspaces; switching changes only the active session cookie. Creation, capacity checks and seeding share the existing serialized transaction. Only the immutable packaged catalog receives simulated fixture authority. Caller-supplied content still enters at tier 0. Lifecycle excerpts are read-only documentary records, while supported scalar claims use existing facts, revisions, provenance and graph tables. Valid dates remain unknown and transaction dates reflect actual loading. No retrospective historical events are manufactured.

`POST /api/session/project-journey` and `/api/session/infrastructure` select the fixed workspace types. `GET /api/project-journey` and `/api/evaluation/project-comparison` require a valid active session. The original Evaluation report endpoint and original infrastructure seed remain unchanged. No runtime dependency on the local engineering harness is introduced.

React uses Vite's same-origin proxy during local development. FastAPI validates session ownership, inputs and production write origins. SQLAlchemy persists workspaces, revisions, evidence, conflicts and edges in SQLite WAL mode. Runtime settings resolve from the repository root. The database is initialized by the backend, and the server seeds each demo workspace from its own synthetic fixtures. [Settings](../backend/app/core/config.py) · [Database schema](../backend/app/database/models.py) · [Fixture](../backend/app/database/fixtures.py)

## Inference and evidence arbitration

1. Ollama runs locally with a configurable model. Groq can run as the primary with optional one-way Ollama fallback. Cloud requests require a server-side credential and explicit consent. Without consent an enabled local route can serve the request. Extracted fields remain editable and require explicit confirmation before ingestion. [Provider](../backend/app/intelligence/provider.py) · [Extraction](../backend/app/intelligence/tasks.py)
2. MiniLM produces 384-dimensional normalized embeddings for similarity ranking. DeBERTa NLI measures contradiction, entailment and neutrality for candidate pairs. Its scores describe model output. Exact memory candidates take precedence, and uncertain semantic relationships can require review. [Neural models](../backend/app/intelligence/neural.py)
3. Deterministic policy chooses one of eight actions from the normalized claim, temporal overlap, recorded evidence and server-assigned authority. Public structured submissions have tier 0. Only designated synthetic fixtures use the highest simulated authority. Ingestion checks evidence against the original text and uses idempotency keys inside a SQLite write transaction. [Arbitration policy](../backend/app/core/arbitration.py) · [Ingestion](../backend/app/memory/ingestion.py)

| Action | Effect |
|---|---|
| ACCEPT | Adds the first claim in a slot |
| MERGE | Adds corroborating evidence to an equivalent claim |
| SUPERSEDE | Replaces a value for its affected valid period |
| MODIFY | Writes an authorized bounded correction |
| COEXIST | Retains compatible claims across contexts, intervals or multivalued predicates |
| QUARANTINE | Retains weaker conflicting evidence outside definitive retrieval |
| DISPUTE | Retains competing claims and abstains where their valid intervals overlap |
| REJECT | Records a deterministically rejected well-formed claim |

## Time and provenance

Facts have stable lineage identifiers. Revisions have separate valid and transaction intervals, using half-open UTC bounds. Valid time answers when a claim applied. Recorded time answers what was known at the requested cutoff. Changes close the prior transaction interval and add revised intervals while retaining old evidence. A late correction therefore changes today's answer about an earlier date and preserves the answer that would have been given before it was recorded. Retrieval applies workspace and time eligibility, excludes quarantine, and cites eligible revisions. [Retrieval and snapshots](../backend/app/memory/retrieval.py)

## Memory Blast Radius

Edges persist as `dependent → prerequisite` between fact IDs. NetworkX projects eligible edges at the requested snapshot. The engine reverses `DEPENDS_ON` and `DERIVED_FROM` for traversal. It applies breadth-first search with stable ordering and a visited set. It excludes the source, handles cycles and diamonds, and returns one shortest witness per affected fact. For mutations, the engine partitions the affected valid interval at revision and edge boundaries so the links in each path must coexist in time. Traversal for a single slice visits each reachable vertex and edge once, with additional work for sorting and materializing paths.

A supersession, correction or dispute can flag affected revisions for review within the same transaction. Values and evidence are retained. Mere corroboration and quarantined claims do not trigger propagation. [Graph engine](../backend/app/graph/engine.py) · [Graph views](../backend/app/graph/views.py)

## API and failure handling

Groq and Ollama keep separate model IDs and readiness. A hosted timeout, connection failure, rate limit, unavailable model or invalid response can trigger one local attempt. The same rolling quota counts both routes per workspace or IP. The inference budget is 30 seconds for Groq-only and 60 seconds for local or hybrid routing. Extraction retains one validation repair within that budget. A successful Ollama fallback can make LLM service available while the overall health stays degraded until the primary is ready. No health check sends prompts or marks a provider ready before schema-valid inference.

GPT-OSS uses best-effort JSON Schema for the application's optional fields. Other configured Groq models retain JSON object mode. The backend validates both with Pydantic and retains exact quote, revision citation and arbitration checks. Attempt telemetry records the route, actual model, fallback reason, outcome, wall time and reported token counts in the existing telemetry table. Response metadata attributes the accepted proposal, interpretation or answer to its actual provider. [Groq structured outputs](https://console.groq.com/docs/structured-outputs)

| Route | Purpose |
|---|---|
| `GET /api/health`, `POST /api/session` | Component readiness and workspace bootstrap |
| `POST /api/memories/extract`, `POST /api/memories/ingest` | Preview proposals and submit reviewed claims |
| `GET /api/memories`, `GET /api/memories/{id}` | List eligible revisions and inspect evidence and audit |
| `GET /api/graph`, `GET /api/impact/{fact_id}`, `GET /api/conflicts` | Temporal graph, impact and conflict views |
| `POST /api/query` | Interpret filters, answer from evidence or request review/abstain |
| `POST /api/demo/event`, `GET /api/evaluation` | Apply enumerated synthetic fixtures and read the saved report |

FastAPI serves its OpenAPI schema at `/openapi.json` and interactive docs at `/docs` in the local backend. The opaque HttpOnly cookie scopes each request to its workspace. Production writes require the configured HTTPS origin. The workspace cookie provides demo isolation. It is not an identity or authorization system for production users. Cloud inference is opt-in. Provider failures leave structured entry and retrieval available. The health route distinguishes database, embedding, NLI and LLM status. [Session transactions](../backend/app/memory/transaction.py) · [Memory routes](../backend/app/api/memory.py) · [Health route](../backend/app/api/routes.py)
