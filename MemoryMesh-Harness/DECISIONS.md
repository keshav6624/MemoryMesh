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
