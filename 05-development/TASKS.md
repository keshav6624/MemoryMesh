# Task backlog and execution dependencies

| Task | M | Depends | Done evidence |
|---|---|---|---|
| T01 env/git/config/health | M0 | — | version output, /health |
| T02 schema/seed/session | M0 | T01 | migration/fixture tests |
| T03 normalize and pure policy | M1 | T02 | eight branches unit tests |
| T04 bitemporal mutation + provenance | M1 | T03 | boundary/replay tests |
| T05 filtered retrieval | M1 | T04 | current, historical, abstain |
| T06 real embedding/NLI adapters | M2 | T03 | real model smoke |
| T07 provider adapters/extraction | M2 | T01 | schema/quote/outage tests |
| T08 impact graph and events | M3 | T04 | cycle/diamond test |
| T09 graph/impact/conflict APIs | M3 | T08 | integration |
| T10 shell, tokens, typed API | M4 | T09 | frontend build |
| T11 explorer/inspector/ingest | M4 | T10 | Mandatory editable per-claim preview with original evidence and warnings. Extract, edit and cancel leave memory unchanged. Only an explicit confirm/save action posts the reviewed claim to ingestion. Test all four interactions. |
| T12 conflicts/timeline/query/eval | M4 | T11 | six routes |
| T13 dataset + baselines | M5 | T05,T06 | fixed split + report |
| T14 security/UI checks | M5 | T12 | isolation + screenshots |
| T15 deploy and test | M6 | T13,T14 | remote URL + restart |
| T16 disclosure/PPT/readme | M7 | T13 | checked facts and licenses |
| T17 video and submit | M8 | T16 | receipt, <=5min |

P1 only after relevant P0 verified: generated prose, dependency suggestions, stress actions. P2 optional keyboard palette/streaming. Assign status in PROGRESS; do not claim complete without evidence. If T06 blocked, fix model or document degraded mode and do not claim AI output. Do not delay T16/17 for optional deploy.
