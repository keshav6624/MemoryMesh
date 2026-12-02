# System architecture

```mermaid
graph LR
 UI[React workspace] --> API[FastAPI]
 API --> EX[Claim extraction adapter]
 EX --> L[Ollama or Groq]
 API --> S[Memory service]
 S --> E[MiniLM candidate search]
 S --> N[DeBERTa NLI]
 S --> P[Deterministic arbitration]
 P --> DB[(SQLite revisions and events)]
 DB --> G[NetworkX impact and snapshots]
 G --> R[Context aware retrieval]
 R --> API
 R --> L
```
Layers: routers validate session, body, rate and time; service orchestrates inference outside write transaction, revalidates candidate revision versions inside transaction; repository is only persistence gateway. Core policy is pure Python, no HTTP/DB/model dependencies. Embedding and NLI wrappers lazy-load once, cache and serialize inference; provider adapters async timeout or run synchronous in bounded threadpool. SQLite is source of truth; NetworkX graph built from snapshot queries, not persisted in memory only. One Uvicorn worker, WAL and foreign keys, no in-memory-only session authority. React queries API using same origin in production; Vite proxy locally. API health distinguishes model readiness, degraded LLM and fatal DB failure.

Flow: text extraction -> human confirmation -> normalize -> retrieve candidate slots and semantic neighbors -> NLI -> policy -> atomic temporal mutations, evidence, events, dependencies and flags -> response. Retrieval: scope/time filters then rank -> resolve disputes -> optional grounded generation. No model output becomes trusted metadata. See DATABASE, API, ALGORITHMS. Restart rebuilds derived indexes from DB. Single process demo not production scale; future PostgreSQL range indexes/vector DB and workers only after profiling.
