from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Row, Select, func, or_, select
from sqlalchemy.orm import Session

from app.core.claims import MULTIVALUED_PREDICATES, context_key, instant, key, predicate_key
from app.core.clock import from_micros, utc_now
from app.core.errors import ApiError
from app.database.models import Event, Evidence, Fact, Revision, RevisionEvidence, Source, Workspace
from app.memory.ingestion import result
from app.schemas.memory import (
    Audit,
    Context,
    Detail,
    EvidenceSummary,
    Filters,
    MemoryList,
    OriginalEvidence,
    Query,
    QueryResult,
    RevisionDTO,
    State,
    VersionSummary,
)


def snapshot(
    ws: Workspace, filters: Filters, state: State | None = None
) -> tuple[Select, int, int]:
    try:
        return snapshot_statement(ws, filters, state)
    except (ValueError, OverflowError) as exc:
        raise ApiError(422, "INVALID_FILTER", str(exc)) from exc


def snapshot_statement(
    ws: Workspace, filters: Filters, state: State | None
) -> tuple[Select, int, int]:
    now = ws.simulated_now if ws.simulated_now is not None else utc_now()
    valid = now if filters.valid_at is None else instant(filters.valid_at)
    known = now if filters.known_at is None else instant(filters.known_at)
    bounds = Revision.valid_from <= valid
    if filters.valid_at is None and filters.known_at is None:
        # An unknown start cannot establish a past fact. An open uncertainty with
        # a future end can still block a definitive answer at the current instant.
        bounds = or_(
            bounds,
            Revision.valid_from.is_(None)
            & or_(Revision.valid_to.is_(None), Revision.state == "DISPUTED"),
        )
    stmt = (
        select(Revision, Fact)
        .join(Fact, Fact.id == Revision.fact_id)
        .where(
            Fact.workspace_id == ws.id,
            Revision.workspace_id == ws.id,
            Revision.tx_from <= known,
            or_(Revision.tx_to.is_(None), Revision.tx_to > known),
            bounds,
            or_(Revision.valid_to.is_(None), Revision.valid_to > valid),
        )
    )
    if filters.entity is not None:
        stmt = stmt.where(Fact.entity_key == key(filters.entity))
    if filters.predicate is not None:
        stmt = stmt.where(Fact.predicate == predicate_key(filters.predicate))
    if filters.context is not None:
        if isinstance(filters.context, Context):
            ctx = context_key(filters.context.environment, filters.context.scope)
        else:
            env, _, scope = filters.context.partition(":")
            ctx = context_key(env, scope or None)
        stmt = stmt.where(Fact.context_key == ctx)
    if state:
        stmt = stmt.where(Revision.state == state)
    return stmt.order_by(Revision.id), valid, known


def dt(value: int | None) -> datetime | None:
    return from_micros(value) if value is not None else None


def evidence_rows(owner: str, ids: list[str]) -> Select:
    return (
        select(RevisionEvidence.revision_id, Evidence, Source)
        .join(Evidence, Evidence.id == RevisionEvidence.evidence_id)
        .join(Source, Source.id == Evidence.source_id)
        .where(
            RevisionEvidence.workspace_id == owner,
            Evidence.workspace_id == owner,
            Source.workspace_id == owner,
            RevisionEvidence.revision_id.in_(ids),
        )
        .order_by(Source.authority.desc(), Evidence.recorded_at, Evidence.id)
    )


def summary(r: Revision, f: Fact, known: int | None = None) -> VersionSummary:
    env, _, scope = f.context_key.partition(":")
    end = r.tx_to if known is None or r.tx_to is None or r.tx_to <= known else None
    return VersionSummary(
        id=r.id,
        fact_id=f.id,
        entity=f.entity_key,
        predicate=f.predicate,
        context=Context(environment=env, scope=scope or None),
        value=r.value_text,
        valid_from=dt(r.valid_from),
        valid_to=dt(r.valid_to),
        valid_precision=r.valid_precision,
        tx_from=from_micros(r.tx_from),
        tx_to=dt(end),
        state=r.state,
        review_required=r.review_required,
        supersedes_revision_id=r.supersedes_revision_id,
    )


def evidence_summary(ev: Evidence, src: Source) -> EvidenceSummary:
    return EvidenceSummary(
        evidence_id=ev.id,
        source_id=src.id,
        source_label=src.label,
        source_kind=src.kind,
        authority=src.authority,
        simulated=src.simulated,
        exact_quote=ev.exact_quote,
        recorded_at=from_micros(ev.recorded_at),
    )


def describe(
    db: Session, owner: str, rows: Sequence[Row], known: int | None = None
) -> list[RevisionDTO]:
    links: dict[str, list[EvidenceSummary]] = defaultdict(list)
    ids = [r.id for r, _ in rows]
    if ids:
        for rid, ev, src in db.execute(evidence_rows(owner, ids)):
            links[rid].append(evidence_summary(ev, src))
    return [RevisionDTO(**summary(r, f, known).model_dump(), evidence=links[r.id]) for r, f in rows]


def list_memories(
    db: Session, ws: Workspace, filters: Filters, state: State | None, limit: int, offset: int
) -> MemoryList:
    stmt, _, known = snapshot(ws, filters, state)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.execute(stmt.limit(limit).offset(offset)).all()
    return MemoryList(
        items=describe(db, ws.id, rows, known), total=total, limit=limit, offset=offset
    )


def detail(db: Session, ws: Workspace, rid: str) -> Detail:
    fact = db.scalar(
        select(Revision.fact_id).where(Revision.workspace_id == ws.id, Revision.id == rid)
    )
    if fact is None:
        raise ApiError(404, "REVISION_NOT_FOUND", "Revision not found in this workspace.")
    rows = db.execute(
        select(Revision, Fact)
        .join(Fact, Fact.id == Revision.fact_id)
        .where(Revision.workspace_id == ws.id, Fact.workspace_id == ws.id, Fact.id == fact)
        .order_by(Revision.tx_from, Revision.id)
    ).all()
    history = [summary(r, f) for r, f in rows]
    originals = [
        OriginalEvidence(
            **evidence_summary(ev, src).model_dump(),
            input_text=ev.input_text,
            input_hash=ev.input_hash,
        )
        for _, ev, src in db.execute(evidence_rows(ws.id, [rid]))
    ]
    ids = {item.id for item in history}
    events = [
        Audit(
            **result(e).model_dump(),
            recorded_at=from_micros(e.created_at),
            observed_at=from_micros(e.observed_at),
            incoming_evidence_id=e.incoming_evidence_id,
        )
        for e in db.scalars(
            select(Event).where(Event.workspace_id == ws.id).order_by(Event.created_at, Event.id)
        )
        if ids.intersection(e.old_revision_ids)
        or ids.intersection(e.new_revision_ids)
        or any(i["fact_id"] == fact for i in e.impacted)
    ]
    selected = next(r for r in history if r.id == rid)
    return Detail(
        revision=RevisionDTO(**selected.model_dump(), evidence=originals),
        evidence=originals,
        history=history,
        events=events,
    )


def evidence_line(fact: RevisionDTO) -> str:
    context = context_key(fact.context.environment, fact.context.scope)
    return f"{fact.entity} · {fact.predicate} · {context}: {fact.value}"


def query(db: Session, ws: Workspace, request: Query, neural=None) -> QueryResult:
    filters = request.filters
    stmt, valid, known = snapshot(ws, filters)
    rows = db.execute(stmt.where(Revision.state != "QUARANTINED")).all()
    trace = [
        "STRUCTURED_FILTERS",
        "NLI_NOT_USED_FOR_QUERY",
        f"CLOCK_MODE={ws.clock_mode}",
        f"VALID_AT={from_micros(valid).isoformat()}",
        f"KNOWN_AT={from_micros(known).isoformat()}",
    ]
    if request.generate:
        trace.append("GENERATION_UNAVAILABLE")
    if request.question:
        trace.append("QUESTION_INTERPRETATION_UNAVAILABLE")
        if not filters.model_dump(exclude_none=True):
            return QueryResult(
                status="REVIEW",
                facts=[],
                disputed=[],
                answer=None,
                cited_revision_ids=[],
                trace=trace,
            )
    blocked = set()
    exclusive_values: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for revision, fact in rows:
        slot = (fact.entity_key, fact.predicate, fact.context_key)
        if revision.state == "DISPUTED":
            blocked.add(slot)
        if fact.predicate not in MULTIVALUED_PREDICATES:
            exclusive_values[slot].add(revision.value_key)
            if len(exclusive_values[slot]) > 1:
                blocked.add(slot)
    contexts = {f.context_key for _, f in rows}
    if blocked:
        status, reason = "ABSTAIN", "AMBIGUOUS_CONFLICT"
        rows = [(r, f) for r, f in rows if (f.entity_key, f.predicate, f.context_key) in blocked]
    elif not rows:
        status, reason = "ABSTAIN", "NO_VALID_EVIDENCE"
    elif filters.context is None and len(contexts) > 1:
        status, reason = "REVIEW", "AMBIGUOUS_CONTEXT"
    else:
        status, reason = "ANSWER", "EXACT_FILTER_MATCH"
    if rows:
        rankings = (
            evidence_rows(ws.id, [r.id for r, _ in rows])
            .with_only_columns(
                RevisionEvidence.revision_id, func.max(Source.authority), maintain_column_froms=True
            )
            .order_by(None)
            .group_by(RevisionEvidence.revision_id)
        )
        authority = dict(db.execute(rankings).all())
        if any(r.id not in authority for r, _ in rows):
            return QueryResult(
                status="ABSTAIN",
                facts=[],
                disputed=[],
                answer=None,
                cited_revision_ids=[],
                trace=[*trace, "NO_VALID_EVIDENCE"],
            )
        scores = {}
        if neural and request.question and status == "ANSWER":
            ranked = neural.similarities(
                request.question,
                [
                    (r.id, f"{f.entity_key} {f.predicate} {r.value_text} in {f.context_key}")
                    for r, f in rows
                ],
            )
            if ranked is None and not (filters.entity or filters.predicate):
                status, reason = "REVIEW", "SEMANTIC_RANKING_UNAVAILABLE"
            if ranked is not None:
                scores = ranked
                trace.append("SEMANTIC_RANKING")
                if not filters.entity and not filters.predicate:
                    rows = [(r, f) for r, f in rows if ranked[r.id] >= 0.45]
                    if not rows:
                        status, reason = "ABSTAIN", "NO_SEMANTIC_MATCH"
        if status == "ANSWER" and any(r.review_required for r, _ in rows):
            status, reason = "REVIEW", "NEEDS_REVIEW"
        rows = sorted(
            rows, key=lambda row: (-scores.get(row[0].id, 0), -authority[row[0].id], row[0].id)
        )
    if len(rows) > 5:
        trace.append("RESULTS_TRUNCATED")
    facts = describe(db, ws.id, rows[:5], known)
    for fact in facts:
        fact.evidence = fact.evidence[:1]
    answer = None
    if status == "ANSWER":
        answer = "\n".join(evidence_line(fact) for fact in facts)
    return QueryResult(
        status=status,
        facts=[] if blocked else facts,
        disputed=facts if blocked else [],
        answer=answer,
        cited_revision_ids=[r.id for r in facts] if answer else [],
        trace=[*trace, reason],
    )
