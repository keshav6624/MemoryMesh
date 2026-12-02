# Evaluation

## Project provider comparison

This later enhancement uses [18 fixed authored probes](../evaluation/project_cases.json): 10 extraction and 8 interpretation inputs. These are project-related supported scalar claims, two explicitly hypothetical changes, date filters and unsupported narrative/metric requests. Labels were frozen before inference; these are not held-out cases. Both providers use the same production prompts and validators, independently, with automatic fallback disabled. No tuning followed the observations. The original M5 report below is unchanged.

The [new machine-readable report](../artifacts/reports/project-comparison.json) records Ollama `llama3.2:3b`: 8/10 fully correct extraction, 9/10 schema-and-application-valid extraction responses, and 5/8 exact filter interpretations (8/8 valid interpretation responses). Replaying the seven supported model-generated filter sets through deterministic retrieval gave 5/7 correct answers/abstentions. The narrative question is excluded from answer scoring. Median inference-request wall time across 18 probes was 8,180.0 ms, excluding deliberate quota waits. Available successful-response attempts reported 6,179 input and 1,156 output tokens; token metadata for the failed extraction response was not returned, so these are partial totals. Per-attempt timings and usage are retained where returned. Schema-only success is not independently scored apart from application validation.

Failures: E5 missed Claim extraction's runtime; E7's hypothetical dated migration failed proposal validation; Q1 introduced an unsupported prod context; Q6 dropped the historical known-at cutoff; Q8 mapped an unsupported narrative question to runtime filters. Exact quote validation is insufficient to establish semantic correctness. Manual review remains mandatory. Original M2 (7/7 original; 3/5 independent with two incorrect claims) and M5 (6/12 supported extraction; NLI macro F1 0.817/30) are separate measurements.

Groq `openai/gpt-oss-20b`: **not_run / GROQ_UNCONFIGURED**. The user explicitly consented to the sanitized comparison, but no runtime credential was configured. No connectivity, accuracy, latency or token claim is made for Groq. Offline transport doubles validate routing failures; they are not model evaluation. The comparison screen shows this absence rather than a zero score.

The Project Journey demonstration contains 51 exact-source lifecycle excerpts, eight scalar runtime claims and three dependency edges. API checks verify reproducible session reuse, original-workspace preservation, source provenance, tier-0 hypothetical contradiction quarantine, unsupported-entity abstention and three impacts with depths 1, 1, 2. Historical retrieval before loading abstains honestly. Actual past milestone snapshots, a verified operational Groq transition and a project-specific trusted mutation replay are **not implemented**; source documents retain the history without fabricated effective dates. Broad why/how questions are documentary browsing, not supported scalar queries.

Focused Chrome checks verified project switching, lifecycle panel, memory counts, impact API, original and new Evaluation reports, 390px width and return to the original fixture with no JavaScript errors. Renewed human review of this enhancement remains pending; prior gate approvals cover the previous release only.

Run `c98c3fbd-aa97-4bef-8774-963f0ea838a4` completed 2 Dec 2026. The report records base commit `abd8b2dde85a` and identifies the uncommitted working tree. The full [JSON report](../artifacts/reports/benchmark.json), [per-query CSV](../artifacts/reports/benchmark.csv), and [raw extraction observations](../artifacts/reports/extraction-test.json) contain the generated evidence. See [reproduction commands](#reproduce-the-benchmark).

## Cohorts and methods

- Seed 42 generated 40 development scenarios (64 questions) and 200 held-out scenarios (320 questions). The held-out mix was 50 updates, 40 disputes, 30 corrections, 30 context cases, 25 untrusted conflicts and 25 duplicates. Each contained an authored expected action sequence, answer or abstention, citation sources, and expected impact IDs. Entities, versions and wording differ by split. Scenario archetypes are shared. Expected outcomes are specified in the generator independently of engine outputs.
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

## Reproduce the benchmark

From the repository root, use the existing Windows environment and pinned CPU model assets. Ollama must be running on loopback with llama3.2:3b for the separate extraction run. The structured benchmark uses isolated SQLite files and the existing CPU models.

```powershell
$env:PYTHONPATH = 'backend'
.\backend\.venv\Scripts\python.exe -m evaluation.generate_cases --seed 42
.\backend\.venv\Scripts\python.exe -m pytest -q evaluation/test_benchmark.py
.\backend\.venv\Scripts\python.exe -m evaluation.neural_eval --output artifacts/reports/extraction-test.json
.\backend\.venv\Scripts\python.exe -m evaluation.run_benchmark --split test --seed 42 --output artifacts/reports/benchmark.json --extraction artifacts/reports/extraction-test.json
```

These commands replace the named output files with a new run. Open **Evaluation** in the running workspace to inspect the saved report. A missing report appears as unevaluated. The saved benchmark reflects a local run and contains the model revisions, dataset hash, and timing and failure observations.
