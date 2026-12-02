# Release quality gates

| Gate | Required evidence | Blocking condition |
|---|---|---|
| G1 environment | git, tools, health, schema/session test | cannot start |
| G2 core | eight actions, temporal and evidence tests | history lost or conflict wrong |
| G3 AI | real embedding/NLI smoke, provider schema test or disclosed outage | fake model or absent NLI |
| G4 official outputs | traceability R1–R6 with code/test path | any required output absent |
| G5 UI integration | build, actual ingestion/graph/query flow | mock API data |
| G6 evaluation | held-out report, baseline methods, failure counts | invented numbers |
| G7 visual/accessibility | 3 viewport checks, keyboard/focus | critical action inaccessible |
| G8 deploy | public URL independent of laptop, persistence/session smoke | if unavailable disclose and use local submission |
| G9 compliance | disclosures, license check, PPT checklist, rules | mandatory omission |
| G10 release | video <=5min, accessible links, form receipt | incomplete submission |

All initially unpassed; mark only with observed evidence. G8 is strategic not mandatory form field; can DEFER with rationale, local demo/repo ready. Never mark G3 passed if all model outputs mocked. If P0 defect unresolved state limitations explicitly; no fabricated proof. Human verifies final checklist and controls submission.
