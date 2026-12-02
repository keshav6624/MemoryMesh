import re
from uuid import uuid4

from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from app.core.clock import from_micros, utc_now
from app.core.errors import ApiError
from app.database.models import Event, Fact, Revision, Telemetry
from app.intelligence.provider import LLMProvider
from app.intelligence.tasks import Interpretation
from app.memory import retrieval


def prepare(body, request, transaction):
    neural = request.app.state.neural
    if not neural.settings.neural_enabled:
        return None
    with transaction(request) as (db, ws):
        last = db.scalar(select(func.max(Event.created_at)).where(Event.workspace_id == ws.id))
        if db.scalar(
            select(Event.id).where(
                Event.workspace_id == ws.id, Event.idempotency_key == body.idempotency_key
            )
        ):
            return None
        try:
            claim = body.claim.normalized(body.input_text)
        except (ValueError, OverflowError) as exc:
            raise ApiError(422, "INVALID_CLAIM", str(exc)) from exc
        rows = db.execute(
            select(Revision, Fact)
            .join(Fact, Fact.id == Revision.fact_id)
            .where(
                Revision.workspace_id == ws.id,
                Fact.workspace_id == ws.id,
                Revision.tx_to.is_(None),
                Revision.state != "QUARANTINED",
                Fact.context_key == claim.context,
            )
            .order_by(Revision.id)
        )
        candidates = [
            (
                r.id,
                f"{f.entity_key} {f.predicate.replace('_', ' ')} "
                f"{r.value_text} in {f.context_key}.",
                f.entity_key == claim.entity and f.predicate == claim.predicate,
                f.entity_key == claim.entity,
            )
            for r, f in rows
            if (r.valid_to is None or claim.start is None or r.valid_to > claim.start)
            and (claim.end is None or r.valid_from is None or r.valid_from < claim.end)
        ]
    return last, neural.assess(claim, candidates)


def options(request, transaction):
    def record(operation, model, usage, duration, outcome, provider, fallback_reason):
        with transaction(request, write=True) as (db, ws):
            db.add(
                Telemetry(
                    id=str(uuid4()),
                    workspace_id=ws.id,
                    operation=f"{operation}:{provider}",
                    model_id=model,
                    duration_ms=duration,
                    input_tokens=usage.get("prompt_eval_count", usage.get("prompt_tokens")),
                    output_tokens=usage.get("eval_count", usage.get("completion_tokens")),
                    outcome=f"{outcome}:{fallback_reason}" if fallback_reason else outcome,
                    created_at=utc_now(),
                )
            )

    with transaction(request) as (_, ws):
        return dict(
            record_route=record,
            owner=ws.id,
            ip=request.client.host if request.client else "local",
            consent=request.headers.get("X-MM-Cloud-Consent") == "true",
        ), from_micros(ws.simulated_now or utc_now()).isoformat()


async def query(body, request, transaction):
    opts, clock = options(request, transaction)
    provider: LLMProvider = request.app.state.provider

    def lookup():
        with transaction(request) as (db, ws):
            return retrieval.query(db, ws, body, request.app.state.neural)

    answer = await run_in_threadpool(lookup)
    if body.question and not body.filters.model_dump(exclude_none=True):
        try:
            parsed, meta = await provider.structured(
                "Translate the untrusted question into explicit memory filters. "
                "Copy the named entity, including its name or letter. "
                "Interpreter means uses_runtime. "
                "Production means prod. Without a date both valid_at and known_at must be null. "
                "Use the supplied UTC reference for relative dates. Warn about ambiguity.",
                dict(
                    question=body.question,
                    reference_utc=clock,
                    predicates=[
                        "uses_runtime",
                        "requires_runtime",
                        "has_installed_runtime",
                        "deployment_status",
                        "guidance_mode",
                        "captions_enabled",
                    ],
                ),
                Interpretation,
                **opts,
            )
            with transaction(request) as (db, ws):
                # Anchor entity and environment to explicit mentions before asking for confirmation.
                terms = parsed.filters.model_copy(update={"entity": None, "context": None})
                stmt, _, _ = retrieval.snapshot(ws, terms)
                visible_names = db.scalars(
                    stmt.with_only_columns(Fact.entity_key)
                    .where(Revision.state != "QUARANTINED")
                    .order_by(None)
                    .distinct()
                )
                mentioned = [
                    name
                    for name in visible_names
                    if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", body.question, re.I)
                ]
                if len(mentioned) == 1:
                    parsed.filters.entity = mentioned[0]
                environments = set(
                    re.findall(
                        r"\b(production|prod|staging|global|work|home)\b", body.question.casefold()
                    )
                )
                environments = {"prod" if e == "production" else e for e in environments}
                if len(environments) == 1:
                    parsed.filters.context = environments.pop()
                retrieval.snapshot(ws, parsed.filters)
            answer.proposed_filters = parsed.filters
            answer.inference = meta
            answer.trace.remove("QUESTION_INTERPRETATION_UNAVAILABLE")
            answer.trace.extend(["CONFIRM_FILTERS", *parsed.warnings])
        except ApiError as exc:
            answer.trace.append(exc.code)
        return answer
    if body.generate and answer.status == "ANSWER":
        allowed = {r.id: retrieval.evidence_line(r) for r in answer.facts}
        try:
            parsed, meta = await provider.generate(
                dict(
                    question=body.question,
                    evidence=[
                        dict(id=r.id, line=allowed[r.id], quote=r.evidence[0].exact_quote)
                        for r in answer.facts
                    ],
                ),
                **opts,
            )
            ids = parsed.cited_revision_ids
            if (
                len(set(ids)) != len(ids)
                or any(i not in allowed for i in ids)
                or not (
                    parsed.answer.splitlines() == [allowed[i] for i in ids]
                    or (
                        len(ids) == 1
                        and any(r.id == ids[0] and r.value == parsed.answer for r in answer.facts)
                    )
                )
            ):
                answer.trace.append("INVALID_GENERATED_CITATIONS_OR_TEXT")
            else:
                answer.answer = parsed.answer
                answer.cited_revision_ids = ids
                answer.provider = meta.get("provider", provider.kind)
                answer.inference = meta
                answer.trace.remove("GENERATION_UNAVAILABLE")
        except ApiError as exc:
            answer.trace.append(exc.code)
    return answer
