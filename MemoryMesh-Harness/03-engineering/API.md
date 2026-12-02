# REST API contract v1

All endpoints `/api/...`, JSON, same-origin session cookie `mm_session` (opaque random 256-bit, HttpOnly, SameSite=Lax or Strict, Secure in HTTPS). Session bootstrap `POST /api/session` returns workspace summary and sets cookie; read requests without session return 401 except health; no workspace ID accepted as authority. Writes validate Origin in production. For cloud inference requests, require explicit user consent via `X-MM-Cloud-Consent: true` on extract/query; absent consent returns 422 or structured-only query. Query only invokes a provider for interpretation/generation if consent and configured mode allow. Standard error `{error:{code,message,request_id,retryable}}`; validation 422, missing 404, unauthorized 401, quota 429, unavailable 503, conflict/stale 409. No internal stack trace. UTC ISO timestamps. Lists `{items,total,limit,offset}` max 100.

| Method/path | Body or parameters | Response |
|---|---|---|
| GET /api/health | none | `{status,db,embedding,nli,llm,mode}` no secrets |
| POST /api/session | none | `{workspace_id,fixture_id,expires_at}` |
| POST /api/memories/extract | `{text}` <=8000 | `{claims,provider,warnings}` proposals only |
| POST /api/memories/ingest | `{claim,input_text,idempotency_key}` | ResolutionDTO; one claim per call |
| GET /api/memories | entity/context/valid_at/known_at/state/limit/offset | list RevisionDTO |
| GET /api/memories/{id} | revision ID | revision, evidence, history |
| GET /api/conflicts | state/limit/offset | conflicts with old/new summaries and event trace |
| GET /api/graph | entity/valid_at/known_at/include_history/limit<=200 | GraphDTO nodes `{id,type,label,state,review_required,revision_id}` edges `{id,source,target,kind}` |
| GET /api/impact/{fact_id} | valid_at/known_at optional | `{root_id,items:[{fact_id,depth,path}],truncated}` |
| POST /api/query | `{question?,filters:{entity?,predicate?,context?,valid_at?,known_at?},generate:false}` | QueryDTO |
| POST /api/demo/event | `{event_key,idempotency_key}` enumerated fixture events only | ResolutionDTO |
| POST /api/demo/reset | `{confirm:true}` | fresh workspace summary, same session |
| GET /api/evaluation | none | `{status:"not_run"}` or verified run report |

Example ingest: `{"claim":{"entity":"Server A","predicate":"uses_runtime","value":"Python 3.12","context":{"environment":"prod","scope":null},"valid_from":"2026-11-25","valid_to":null,"evidence_quote":"Server A migrated to Python 3.12 on 2026-11-25","intent":"UPDATE"},"input_text":"Server A migrated to Python 3.12 on 2026-11-25","idempotency_key":"uuid"}`. Public source defaults unverified; use demo/event for verified simulation. Result `{action:"QUARANTINE",event_id:"...",new_revision_ids:["..."],old_revision_ids:["..."],reason_codes:["LOW_AUTHORITY"],nli:{label,score,model},affected:[]}` (illustrative). If same idempotency key and same hash return stored result; different hash 409. Model failures explicitly degraded; extraction 503, structured ingestion can proceed only under deterministic safe policy and label NLI unavailable. Query defaults context global if unspecified only when unambiguous; multiple contexts -> REVIEW. Generate only after cloud consent. UI must consume OpenAPI or typed TS equivalents. No external arbitrary URL/source trust endpoints.

Session and graph responses also expose `clock_mode` and `logical_now` (workspace time); fixture demo event keys are enumerated: `verified_migration`, `untrusted_conflict`, `staging_runtime`, `equal_authority_dispute`. The server sets simulated recorded dates for these actions; the client cannot supply transaction time or authority. Replaying an already-applied fixture event returns its existing result or an explicit 409; no time reversal.
