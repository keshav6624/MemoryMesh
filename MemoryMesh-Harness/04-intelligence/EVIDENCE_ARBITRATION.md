# Canonical arbitration policy and precedence

Authority 0 unknown/unverified public, 1 user assertion, 2 trusted document (server policy), 3 verified simulated authoritative record (server-only fixtures). In public demo manual text is 0 or 1; never allow source escalation from body. Authority is policy tier, not proof. Compare overlapping same slot (entity/predicate/context) with exclusive cardinality; different context independent. NLI signal recorded but structured exclusivity dominates for known predicates. Plan actions deterministically in this order:

| Order | Condition | Action |
|---|---|---|
| 1 | Invalid schema/quote/time/unsupported relation | REJECT (422 if malformed); no active mutation |
| 2 | Equivalent normalized claim same context and interval | MERGE evidence; preserve history; never upgrade trust from low source |
| 3 | No related claim | ACCEPT (low authority labelled unverified) |
| 4 | Related but different context, nonoverlap or multi-valued compatible | COEXIST |
| 5 | Overlap incompatible with stronger existing authority | QUARANTINE; existing unchanged |
| 6 | Explicit UPDATE, known effective date, authority >= existing and >=2, no unresolved ambiguity | SUPERSEDE; split affected intervals; preserve versions |
| 7 | Explicit CORRECT, known date, authority >= existing and >=2, bounded correction known | MODIFY; bitemporal copy-on-write correction |
| 8 | Otherwise conflicting overlap or unclear context/time | DISPUTE; store competing claim and open conflict; query abstains over overlap |

If higher-authority ASSERT contradicts, no inferred change; dispute. Resolve multiple overlapping claims as group; any unresolved ambiguity -> dispute, not partial overwrite. If low authority conflicts with equally low -> dispute. Compare maximum supporting source tier at current recorded snapshot. MERGE only same interval or exact semantic identity; additional non-identical interval -> independent claim and review if overlap ambiguous. Confirm explicit UPDATE/CORRECT from quote and source metadata, not model alone. No broad open-world inference. Rejected/invalid claims do not affect graph; QUARANTINE does not propagate; DISPUTE may flag dependents review when formerly definite fact becomes uncertain; SUPERSEDE/MODIFY propagate from affected prerequisite fact IDs. Atomic plan includes revisions, evidence links, conflicts, edges, reason codes and impact. Test precedence table every branch, replay and concurrency.
