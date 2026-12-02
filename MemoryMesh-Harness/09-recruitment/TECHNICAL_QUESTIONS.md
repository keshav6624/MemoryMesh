# Technical cross-questioning guide

| Question | Answer direction (adapt to actual code) |
|---|---|
| Why isn't RAG enough? | similarity ranks relevance, not temporal truth or source trust |
| What does MiniLM produce? | normalized dense vectors; cosine dot product; not truth |
| What does NLI classify? | premise/hypothesis entailment/contradiction/neutral; model label map checked |
| NLI says neutral for different versions? | exclusive slot and overlapping interval still structured conflict |
| Why not latest wins? | late unreliable or different-context source can be wrong |
| Valid vs recorded time? | world applicability vs system belief; Nov25 migration learned Nov28 |
| Why half-open intervals? | boundaries unambiguous; no double valid at switch |
| Why copy-on-write? | preserve prior belief and provenance for replay |
| How prevent concurrent lost updates? | inference outside transaction, compare versions then atomic write |
| BFS complexity? | O(V+E) plus sorting/path materialization; visited handles cycles |
| Why reverse edges? | stored dependent -> prerequisite; impact goes prerequisite -> dependent |
| Are affected facts false? | no, require revalidation; dependency may still hold |
| Why no GNN? | explicit graph traversal sufficient, no training data required |
| Confidence calibrated? | NLI probability is label score; authority heuristic not truth probability |
| How handle disputes? | preserve evidence, abstain for overlapping slot |
| How prevent prompt injection? | treat text as data, schema/quote/policy, no tools or SQL |
| How hosted Ollama? | local only; server uses cloud adapter, CPU models on host |
| How benchmark fair? | identical raw stream/model/query/split, compare policies, count failures |
| How scale? | indexed slots, vector index and PostgreSQL later; measured limits now |
| What did AI write? | disclose actual log; explain own decisions/tests |

Practice drawing schema and explaining sample transaction from memory. For each answer reference actual path and test; if not implemented, explicitly say planned or limitation.
