# Error and degraded-mode policy

| Failure | Backend | UI |
|---|---|---|
| invalid schema/time/quote | 422 with field error | preserve form, focus invalid input |
| extraction timeout/JSON error | 503 LLM_UNAVAILABLE after bounded retry | structured entry, retry |
| NLI unavailable | explicit null nli, safe exact-slot only; ambiguous DISPUTE | degraded banner; no fabricated score |
| embedding unavailable | exact slot only, label degraded; no semantic ranking claim | filter search usable |
| DB locked or stale revision | retry one transaction or 409/503 | retry same key, refresh |
| unresolved conflict | query status ABSTAIN/REVIEW, 200 | show competing evidence |
| quota | 429 retry-after | disable retry until allowed |
| missing artifact | status not_run | no chart |
| session expired | 401 | create new isolated demo only after notice |

Log request ID, operation, duration, sanitized error and mode. Never expose stack trace, API key or prompt. No silent provider switch: remote consent required and mode returned. Keep mutation atomic, rollback on any graph/evidence error. Test duplicate retry and failed partial transaction. Health indicates DB fatal vs optional provider degraded. Preserve existing data on transient frontend fetch failure and show stale indicator. No endless retries.
