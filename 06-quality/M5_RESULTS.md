# M5 evaluation results

Run `c98c3fbd-aa97-4bef-8774-963f0ea838a4` completed 2 Dec 2026. The report records base commit `abd8b2dde85a` and identifies the uncommitted working tree. The full [JSON report](../artifacts/reports/benchmark.json), [per-query CSV](../artifacts/reports/benchmark.csv), and [raw extraction observations](../artifacts/reports/extraction-test.json) contain the generated evidence. Reproduction commands are in the [README](../README.md#reproduce-m5-on-windows).

## Cohorts and methods

- Seed 42 generated 40 development scenarios (64 questions) and 200 held-out scenarios (320 questions). The held-out mix was 50 updates, 40 disputes, 30 corrections, 30 context cases, 25 untrusted conflicts and 25 duplicates. Each contained an authored expected action sequence, answer or abstention, citation sources, and expected impact IDs. Entities, versions and wording differ by split. Scenario archetypes are shared. Gold is defined in the generator independently of engine outputs and awaits human review.
- All three systems receive the same ordered raw events, question text and known-at cutoff. Semantic RAG picks the single highest MiniLM cosine score, breaking ties by event index. The recency variant ranks by 0.8 × cosine + 0.2 × normalized timestamp, with no access to future-recorded events. Both rank raw events without source, validity or context filters. MemoryMesh uses the existing structured ingestion and retrieval, with explicit user-supplied entity, predicate, context and timestamps. Its arbitration result is scored independently of DeBERTa. The comparison measures those policy differences on synthetic inputs.
- Development ran first with the specified weights. No rules, models or thresholds were tuned on the test outputs. The fixed NLI label set was run once during development and repeated for the recorded test run with unchanged settings. The 20 Ollama texts are a different authored cohort and never feed the structured scores.
- Correct retrieval requires the expected status, and for an answer the exact entity, predicate, context and value. Current includes all questions without a historical label. Stale is an obsolete value in the correct current slot, rather than every possible wrong answer. Coverage counts definite answers. Selective accuracy divides correct answers by definite answers. Provenance checks the original quote, authority and recorded timestamp against authored supporting events, including both sides in disputes. Impact exactness checks IDs, path lengths/edges and persisted review flags, with either shortest diamond witness accepted.

## Observed comparison

| System | Correct / 320 | Current / 230 | History / 90 | Stale | Correct abstentions / 70 | Provenance / 290 | Overwrites prevented / 25 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Semantic RAG | 158 | 95 | 63 | 50 | 0 | 158 | 10 |
| Semantic + recency | 165 | 105 | 60 | 0 | 0 | 165 | 0 |
| MemoryMesh | 320 | 230 | 90 | 0 | 70 | 290 | 25 |

Macro accuracy by category was 46.1%, 50.0% and 100% respectively. Selective accuracy was 49.4%, 51.6% and 100%. MemoryMesh answered 250/320 and abstained on the other 70. Semantic-only ranked the prior value first in all 50 update cases. Recency recovered the updates but selected the newer unverified value in all 25 adversarial cases. Both baselines answered all 40 disputes and all 30 no-answer context cases. The 100% stale reduction is relative to semantic-only RAG on this set. Recency also had zero stale answers under the stated definition.

The structured engine matched 424/424 expected actions across seven action types. REJECT remains covered by the deterministic suite. Blast Radius matched 200/200 cases, including **6 nonempty scenarios**, with 18 true affected IDs, zero false positives and zero misses. The report contains 317 result or provenance mismatch rows across the systems, including 162 wrong semantic answers and 155 wrong recency answers. These are synthetic policy results with explicit filters and curated labels.

DeBERTa macro F1 was **0.817 on 30 pairs** (10 per class), below the 0.85 target. Five of ten neutral pairs were mislabeled. For example, the staging/production Rust version pair was interpreted as contradiction and a runtime requirement as entailment of actual use. Ollama fully matched **6/12 supported inputs**, correctly abstained on **6/8** remaining texts, missed six expected claims and returned six extra claims. Two inputs returned validation errors. M2 retains its separate recorded results of **7/7 original supported inputs** and **3/5 independent supported inputs**, with two incorrect independent proposals. Review and explicit confirmation remain required.

## Operational scope

| System | Median / p95, 320 uncached queries (ms) | Cache cold median / p95, n=20 (ms) | Warm repeat median / p95, n=20 (ms) |
|---|---:|---:|---:|
| Semantic RAG | 108.680 / 258.167 | 122.605 / 364.931 | 0.067 / 0.131 |
| Semantic + recency | 110.415 / 218.495 | 120.643 / 280.172 | 0.074 / 0.106 |
| MemoryMesh | 66.323 / 174.495 | 81.771 / 205.174 | 5.980 / 12.254 |

The model stayed resident while embedding caches were cleared for each scored query. Warm measurements reissued the same first 20 queries. MemoryMesh includes database reads and applies eligibility before embedding ranking, while the in-process baselines rank the raw pool without SQLite access. Elapsed timings exclude HTTP, ingestion and Ollama. The initial embedding including model load was 31.880 s. Peak benchmark Python working set was 592.75 MiB on the Windows i5-13500H host, excluding Ollama. Separate Ollama per-call model IDs, token counts, failures and timings appear in the reports. These figures provide local observations with tiny per-case corpora. Hosted evaluation and capacity remain open.

## Screen and gate evidence

The workspace-scoped Evaluation screen loaded the same run as the saved JSON in Chrome. The missing-report state is tested separately. The table scrolls within its region on mobile. The [1440×900](../artifacts/reports/m5-evaluation-1440.png), [1280×720](../artifacts/reports/m5-evaluation-1280.png), and [390×844](../artifacts/reports/m5-evaluation-390.png) screenshots are from the real application. Browser assertions covered category selection by keyboard, modal Escape and focus return, a 720×450 reflow check, unauthenticated report access (401), distinct session graphs and foreign impact access (404). The adjusted control border contrast was 3.81:1 against white, and sampled text/focus contrasts were 5.02:1 or higher. The developer manually verified the M4 workflows and M5 evaluation results and approved G5, G6 and G7 on 2 Dec 2026. The recorded evidence satisfies those gates.

**Post-polish verification.** Regeneration from seed 42 reproduced both split files byte for byte. Dataset and extraction hashes and per-system CSV counts matched the saved report. The current Evaluation screen passed live Chrome report, reflow, keyboard/focus and session isolation checks. The recorded run and inference outputs were retained.
