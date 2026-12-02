# Algorithm overview and complexity

1 Normalize Unicode, explicit aliases, slot key `(entity,predicate,context)`; validate date and evidence. Preserve exact quote.
2 Candidate union exact slot index + semantic top-k (k=8, threshold .45 initial); exact slot never omitted. Encode normalized text once. Cosine via normalized vectors dot product. O(Nd) scan prototype, N bounded. Cap NLI comparisons at 8, exact-slot conflicts over cap abstain/review rather than silently skip.
3 NLI pair old text premise/incoming hypothesis; evaluate both directions for entailment; store label probabilities from actual model config. Check exclusivity, interval overlap, context and source independently; NLI is linguistic signal, not authority.
4 Arbitration per EVIDENCE_ARBITRATION; evaluate all overlapping exact-slot values; ambiguous multi-candidate -> DISPUTE. Atomic copy-on-write transaction after stale candidate check.
5 Reverse dependency BFS from changed old fact IDs across DEPENDS_ON/DERIVED_FROM edges active at snapshot. Queue `(id,depth,path)`, visited seeded roots, stable sort; O(V+E) traversal plus path output cost; mark review in new revisions. No false downstream contradiction.
6 Retrieval filter session + tx/valid + context first, exact entity/property first then cosine rank; disputes block definitive answer. Ground generation on bounded facts and citations; return raw evidence if provider unavailable.

Test pure algorithms independently with fixed inputs; use real models in separate evaluation. Document worst case exact-slot collision and current memory cap. Never claim causal inference or calibrated probability. See intelligence files for precedence and temporal details.
