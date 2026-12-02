# Requirement traceability matrix

## M3 evidence · G4 VERIFIED

The human independently reproduced the canonical migration, two unique downstream impacts, dependency paths and historical snapshot, and approved G4 on 2 Dec 2026. R1–R6 are mapped below.

| Requirement | Implementation and reproduction |
|---|---|
| R1 graph, R8 dependencies | `backend/app/graph/{views,engine}.py` and GET graph/impact. `test_graph_at_both_cutoffs_and_workspace_boundary` checks stored direction, identities and evidence. `test_diamond_cycle_self_duplicate_and_ineligible_edges` checks shortest paths and uniqueness. |
| R2 contradiction, R7 model scores | Existing arbitration and neural adapters, disposable M1/M2 smokes; M3 GET conflicts resolves old/new revision summaries and the recorded event. |
| R3 temporal reasoning | `test_correction_preserves_previous_belief_and_both_remainders`, `test_graph_path_requires_simultaneous_dependency_intervals` and the edge recorded-cutoff regression. |
| R4 provenance | Revision detail, graph evidence/source references, stored edge evidence, triggering event ID, affected paths. Smoke compares migration with the prior recorded snapshot. |
| R5 retrieval | `app/memory/retrieval.py` enforces snapshot eligibility, dispute abstention and review on relevant dependencies. Full regression suite and real M2 smoke. |
| R6 conflicting-input demonstration | Trusted migration and public contradiction in [M3 API transcript](M3_SMOKE.txt); M1 and real M2 demonstration scripts also passed. UI and final submission video remain later milestones. |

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

## M4 integration evidence · G5 VERIFIED

| Requirements | Frontend integration |
|---|---|
| R1, R3, R4, R8 | Explorer, Timeline and the inspector render persisted graph relationships, selected revisions, dual UTC cutoffs, dependency paths and provenance. |
| R2, R6, R7 | Server-owned demo actions drive actual migration, quarantine and dispute results. Conflicts shows competing claims, authority and the returned model score when available. |
| R5 | Query Lab supports confirmed filter previews, cited structured answers, provider fallback, review and abstention. |
| Claim confirmation | Add memory keeps extraction separate from ingestion. Reviewed fields and exact evidence remain editable and Cancel does not submit. |
| Evaluation status | The workspace-scoped API returns the current unevaluated state. M5 owns measured results. |

## M5 evidence · G6/G7 VERIFIED

The held-out evaluation tests R2–R8 where applicable using 200 synthetic streams, 320 questions per system, 30 separately scored real NLI pairs and 20 separate local Ollama extraction probes. The report includes error cases and preserves the independent M2 results. See [methodology, results and browser evidence](../EVALUATION.md). T14 reused production session isolation, confirmed the report matched its artifact and observed keyboard operation, focus return and three viewport screenshots.


**Human sign-off, 2 Dec 2026.** The developer manually verified the M4 workflows and M5 evaluation results. G5 uses the real ingestion, graph and query flows. G6 uses the frozen held-out report and documented baselines and errors. G7 uses recorded three-viewport, keyboard and focus checks. Hosted persistence and public deployment remain under G8.


## Post-M5 enhancement · renewed review pending

- Provider configuration, consent, shared quotas, route/model telemetry and fallback: backend/tests/unit/test_hybrid_provider.py, including local fallback after a failed cloud evidence repair. Mocked transport results do not verify Groq connectivity.
- R1/R4/R5/R8 project snapshot: backend/tests/integration/test_journey.py covers fixed catalog loading, session reuse, source references, unsupported retrieval, real graph paths and workspace isolation. Original infrastructure fixtures are unchanged.
- R2/R6: hypothetical tier-0 runtime contradiction is quarantined and idempotent. No public project trust escalation endpoint exists.
- R3: unknown effective dates are preserved and pre-load recorded snapshots abstain. Historical lifecycle evolution is documentary only; project-specific retrospective temporal replay is not claimed.
- New comparison: evaluation/project_cases.json and artifacts/reports/project-comparison.json; distinct from original synthetic M5 and independent M2 results. Groq is not_run; Ollama failures remain visible.
- UI: existing screens expose workspace switching, lifecycle evidence and separate comparison with honest unrun states. Focused Chrome and 11 frontend tests passed. G3-G7 affected scopes require renewed human approval; G8 deployment prerequisites remain open.
