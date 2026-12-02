# Requirement traceability matrix

**Final G3 sign-off, 2 Dec 2026.** T06 passed real CPU embedding/NLI checks. T07 passed local Ollama schema, quote and outage checks. The human reproduced the smoke and reviewed the independent errors. R4/R6 confirmation evidence is in test_extracted_claim_requires_separate_reviewed_submission in backend/tests/integration/test_memory.py. M4 T11 owns editable review and explicit save. Before public deployment verify Groq connectivity, expired-workspace cleanup and capacity. Continue reporting measured component readiness and preserving structured fallback.

## M2 verification · 2 Dec 2026

| Requirement | Observed evidence |
|---|---|
| R2 and R7 | `backend/app/intelligence/neural.py` records both NLI directions, labels and source model revision. Four explicit real-model tests cover embeddings and all three labels. The live Python 3.9 contradiction scored 0.99279 and M1 assigned quarantine using server authority. |
| R3 and R4 | The live query returned Python 3.10 for Nov 26 as known Nov 27, with the original revision and evidence. Confirmed structured input travels through the original M1 transaction. |
| R5 | Question preview, workspace/temporal eligibility, MiniLM ranking, citation checks, ambiguous-context review, dispute abstention and outage fallback are exercised by the real smoke and the integration suite. |
| R6 | Local Ollama extracted a synthetic low-authority contradictory claim. Trusted changes used the existing simulated fixture. Raw inputs, model proposals and API outcomes are in [M2_SMOKE.txt](M2_SMOKE.txt) and [M2_EXTRACTION.txt](M2_EXTRACTION.txt). |

| M2 task / gate | Completion evidence |
|---|---|
| T06 / G3 | Pinned MiniLM and DeBERTa CPU smoke and four separately collected real-model tests. See `backend/tests/model_smoke_m2.py` and the [application rerun](M2_SMOKE_REVIEW.txt). |
| T07 / G3 | Ollama schema output, verbatim quote checks, provider outage, quota-bounded repair and deterministic structured fallback. Original cohort 8/8 expected claims. On the independent set 3/5 matched and two incorrect proposals needed human correction. All six non-factual inputs across the two cohorts produced empty lists. [Original rerun](M2_EXTRACTION_REVIEW.txt) · [Independent cases](M2_INDEPENDENT.txt) |

G3 awaits human review. The gate accepts a real provider schema test or disclosed outage. The Ollama path supplies live evidence. Groq account/model connectivity remains unverified pending an approved credential. Held-out release evaluation, graph propagation and deployment remain open at their respective gates.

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

## Evidence at M1 technical review · 2026-12-02

| ID | Implemented and checked | Remaining evidence |
|---|---|---|
| R1, R8 | Ingestion records provenance-linked `SUPERSEDES` and `CONTRADICTS` between stable facts. `test_mutation_edges_connect_fact_lineages_and_original_evidence` verifies both relationship kinds. | M3 dependency traversal, review propagation and graph/impact APIs, then UI and demo evidence. |
| R2 | `backend/app/core/arbitration.py` applies eight ordered actions. `test_policy` exercises precedence and source authority. API tests verify stored disputes, quarantine and abstention. | Real NLI smoke and integration in M2. |
| R3 | `backend/app/memory/ingestion.py` and `retrieval.py` preserve both time axes. `test_trusted_migration_boundaries_and_provenance` and `test_correction_preserves_previous_belief_and_both_remainders` check exact cutoffs and both unaffected pieces. | Timeline UI and release demonstration. |
| R4 | Revision detail returns exact quotes, original input, digest, source, related revisions and audited changes. `test_duplicate_merge_is_copy_on_write` and the migration/edge tests verify evidence lineage. | Source inspector UI and release demonstration. |
| R5 | `backend/app/memory/retrieval.py` filters both time axes and context. `test_contexts_coexist_and_unknown_scope_requires_review`, `test_dispute_blocks_only_overlapping_valid_segment` and `test_query_without_supporting_evidence_cannot_answer` exercise review and abstention. | M2 semantic ranking and later held-out retrieval comparison. |
| R6 | `backend/scripts/smoke_m1.py` executed all five requested scenarios on isolated SQLite, including conflict over HTTP and a private server-owned correction. | Frontend integration and authentic recorded demonstration. |
| R7 | Evidence exposes server-assigned source tiers, and arbitration explicitly records `NLI_UNAVAILABLE`. Tests assert absent NLI and the deterministic provider. | Actual NLI outputs and evaluated uncertainty behavior in later milestones. |

The [development log](DEVELOPMENT_LOG.md) records 59 passing backend tests, 5 passing frontend tests and the smoke results. The M1 implementation is uncommitted and G2 awaits human review. Final gate, video, release commit and benchmark evidence are pending.

### Final G2 technical audit · 2026-12-02

| Requirement | Additional verification |
|---|---|
| R2, R5 · Resolution and abstention | `test_duplicate_prefers_eligible_lineage_to_quarantine`, `test_trusted_update_cannot_decide_between_multiple_incumbents` and `test_exclusive_values_in_snapshot_abstain_even_without_a_dispute_marker` cover overlapping incumbents, selection of a merge target and withholding a definite answer. |
| R3, R4 · Time and provenance | `test_bounded_supersession_keeps_supported_remainders_and_prior_snapshot` checks inclusive starts, exclusive ends and both original-evidence remainders. `test_merge_on_either_side_preserves_dispute_and_evidence_at_cutoff` compares evidence IDs and source tiers and verifies the open conflict. |
| R4, R7 · Durable evidence and authority | `test_idempotency_serializes_writes_and_rejects_changed_payload` counts persisted rows after concurrent replay. `test_public_bounded_correction_carries_only_public_authority` verifies the public fixture boundary and public tier 0. |
| R6 · Conflicting-input demonstration | Five live scenarios passed. The smoke also read the quarantined revision over HTTP and checked both disputed values. The staging 3.12 scenario used public ingestion and the bounded correction used the internal fixture transaction. |

Final technical run passed 66 backend tests and 5 frontend tests. The [development log](DEVELOPMENT_LOG.md) records actual commands and gate status. Human G2 approval is pending.
