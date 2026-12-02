# Component contract

| Component | Inputs and behavior |
|---|---|
| AppShell | active route, workspace, health; semantic nav and main |
| GraphCanvas | GraphResponse, selected ID, filter; stable positions on selection |
| MemoryNode | revision/entity ID, label, status, type, review flag; accessible text |
| InspectorPanel | selected revision, evidence, history, impact; close returns focus |
| MemoryTable | rows, pagination, filter; empty/loading/error |
| MemoryForm | structured or text proposal, validation, idempotency key |
| VersionDiff | old/new facts, intervals, source; not solely red/green |
| ResolutionTrace | ordered reason codes and real NLI scores |
| TimelineControls | valid_at and known_at, UTC, explicit apply |
| EvidenceBlock | quote, source ID/type, authority, recorded time |
| ImpactList | path IDs, depth, review flag, no false invalidation |
| QueryPanel | filters, result IDs, optional grounded text |
| BenchmarkTable | report metadata, baseline metrics, run state |

Use native buttons/inputs or accessible shadcn primitives. API query keys include workspace and filters; mutations invalidate graph, memories, conflicts and timeline. Never store secrets in JS. On loading keep selected record if still valid. Components are functional, not static mock panels; any unavailable action must be disabled with a reason.
