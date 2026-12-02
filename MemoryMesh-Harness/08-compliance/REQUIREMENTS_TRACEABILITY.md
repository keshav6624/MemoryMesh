# Requirement traceability matrix

| ID | Official need (paraphrased) | Proposed implementation | Verification evidence |
|---|---|---|---|
| R1 | memory graph and relationships | NetworkX, typed DB edges, React Flow | graph API, cycle/diamond test, demo |
| R2 | detect/resolve contradictions, replace/modify/coexist/reject | NLI + policy eight actions | actual model smoke, policy tests |
| R3 | temporal reasoning | valid/tx revisions and timeline | boundary/correction tests |
| R4 | provenance tracking | source/evidence, exact quote, audit | source/merge/known-at tests |
| R5 | context-aware retrieval | scoped/time/context filter, semantic rank, abstain | query tests and held-out comparison |
| R6 | demo conflicting input | migration/weak claim/dispute fixtures and user input | recorded authentic 5-min demo |
| R7 | confidence | NLI score, tier, heuristic uncertainty | score mapping, no fake probability |
| R8 | dependency relationships | impact BFS + revalidation | impacted ID set tests |

Source: https://snh.hiringspectov.com/tracks/ai/ checked 2026-12-02. All mapped, not implemented. During M3/M7 append actual code path, test name, run output, commit, video timestamp and status for each. No row marked passed solely because doc exists. G4 blocks complete claim if R1–R6 missing. R7/R8 also challenge capabilities, not optional. Demo shows source and context, not just graph appearance. If limitation persists report clearly.
