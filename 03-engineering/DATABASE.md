# Database schema — canonical persistence

Use SQLite with `PRAGMA foreign_keys=ON`, WAL, busy_timeout=5000; SQLAlchemy 2 models; one write transaction per ingestion. All IDs UUID strings, timestamps ISO UTC with fixed microseconds or integer epoch micros; use one representation consistently. All data scoped by workspace_id; composite foreign keys `(workspace_id,id)` prevent cross-workspace links. Every referenced table has UNIQUE(workspace_id,id). `NULL` valid bounds mean unknown/unbounded only per documented flags: default missing valid_from = unknown, do not present as historically true. For MVP unknown start is eligible only for current query if `valid_to` null and state active; explicit historical query excludes unknown start. Date-only -> UTC midnight, day precision stored; no inferred year.

| Table | Columns (in addition to workspace_id) |
|---|---|
| workspaces | id PK, session_token_hash unique, created_at, last_seen_at, expires_at, fixture_id |
| sources | id, kind enum, authority int 0..3, label, simulated bool, created_at |
| evidence | id, source_id, exact_quote, input_hash, recorded_at, input_text (bounded) |
| facts | id, entity_key, predicate, context_key, created_at |
| revisions | id, fact_id, value_text, value_key, valid_from, valid_to, valid_precision, tx_from, tx_to, state enum, supersedes_revision_id nullable, embedding blob nullable, review_required bool |
| revision_evidence | revision_id, evidence_id, PK pair |
| edges | id, from_fact_id, to_fact_id, kind, valid_from, valid_to, tx_from, tx_to, provenance_evidence_id nullable |
| events | id, idempotency_key, action, reason_codes JSON, incoming_evidence_id, old_revision_ids JSON, new_revision_ids JSON, nli JSON, impacted JSON, created_at, request_hash |
| conflicts | id, event_id, old_revision_id, incoming_revision_id, state (OPEN/RESOLVED/QUARANTINED), created_at |
| telemetry | id, operation, model_id, duration_ms, input_tokens nullable, output_tokens nullable, outcome, created_at |

`facts` represent stable claim identity for one slot + value lineage (one fact per distinct claim lineage; slot is entity/predicate/context, may contain multiple facts). New value during SUPERSEDE creates new fact; splits and corrections create revisions on corresponding lineage; `supersedes_revision_id` refers old revision. Edges reference fact IDs so review can target old prerequisites; display resolves revision at requested snapshot. SUPERSEDES/CONTRADICTS edges between separate facts; evidence links are join rows, not graph edges if not displayed. Add indexes `(workspace_id,entity_key,predicate,context_key)`, revisions `(workspace_id,fact_id,tx_to,valid_from,valid_to)`, edges `(workspace_id,to_fact_id,kind,tx_to)`, events `(workspace_id,idempotency_key)` unique. Scope all lookups. Validate intervals start < end; tx_from < tx_to; no overlapping resolved active values for exclusive slot at same recorded snapshot. Disputed/quarantined exceptions excluded from definitive retrieval.

Bitemporal mutation: close old row tx_to at event time, insert copies with new tx_from and corrected valid interval/state; never overwrite old value/validity. Merge evidence by copy-on-write revision and copy previous evidence links; old snapshot still sees only then-known evidence. Review flag changes also copy-on-write revisions. Source/evidence immutable. Use monotonic per workspace transaction time (max(now,last+1µs)), one timestamp per event. Reset deletes only current isolated demo workspace children and reseeds in transaction; explicit confirmation. TTL cleanup after evaluation or configured 7 days; never silently delete active submission data. Backup using SQLite backup API, not copy live WAL file. No manual SQL from model.

## Simulated time versus real audit time
For reproducible historical fixtures, distinguish simulated transaction time from actual application audit time: add `workspaces.clock_mode` (REAL or SIMULATED), `workspaces.simulated_now` nullable, and `events.observed_at` (actual server UTC). Server-owned fixtures may advance a strictly monotonic simulated clock to their fixed recorded dates; manual actions in a simulated workspace advance that clock monotonically and show it in UI. Never allow clients to backdate transaction time. Production/real workspaces use server UTC. `events.created_at` is the logical transaction time; observed_at is actual execution time. Query defaults to workspace logical now. Label simulated data and time explicitly; evaluation independently controls fixture clock. TTL and rate limits use actual server UTC.
