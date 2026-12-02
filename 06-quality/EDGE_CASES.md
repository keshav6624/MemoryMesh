# Edge-case matrix

| Case | Expected handling |
|---|---|
| date-only vs timestamp | normalized UTC and precision retained |
| unknown date | current-only eligibility; historical not fabricated |
| future effective update | not current until valid start; preserve old interval |
| late correction | preserve prior recorded belief |
| bounded update | no unsupported recurrence |
| overlapping equal-trust assertions | dispute, abstain |
| low-trust later claim | quarantine |
| high-trust assertion without explicit update | dispute, not overwrite |
| install vs active runtime | distinct predicate |
| multi-valued property | coexist if compatible |
| same text different contexts | independent slots |
| duplicate same interval | merge evidence, no authority escalation |
| semantically similar different entity | no auto merge |
| >candidate limit | review rather than skip conflict |
| graph cycle or diamond | visited set, no repeated node |
| changed prerequisite historical interval | overlap-specific review |
| stale concurrent write | re-evaluate or 409 |
| LLM unsupported quote | reject proposal |
| untrusted prompt instruction | not executed |
| session reset other ID | denied/no effect |
| no benchmark | not_run |

Add tests for every case that is in MVP scope. Clearly disclose unsupported ambiguous date parsing, aliases and inferred dependencies. Never create arbitrary trusted source from client. Regression cases preserved after fix.
