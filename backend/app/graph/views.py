"""Read projections; database transactions and clock come from the existing API."""

from uuid import UUID, uuid5

from sqlalchemy import select

from app.core.claims import key
from app.core.clock import from_micros, utc_now
from app.core.errors import ApiError
from app.database.models import Conflict, Edge, Event, Fact, Revision
from app.graph.engine import bounds, downstream, recorded, reverse_graph
from app.memory import retrieval
from app.memory.ingestion import result


def edges_at(db, ws, known, valid):
    return [
        e
        for e in db.scalars(select(Edge).where(*recorded(Edge, ws.id, known)).order_by(Edge.id))
        if bounds(e)[0] <= valid < bounds(e)[1]
    ]


def graph(db, ws, filters, history, limit):
    stmt, valid, known = retrieval.snapshot(ws, filters)
    rows = db.execute(stmt.order_by(None).order_by(Fact.id, Revision.id).limit(limit + 1)).all()
    active = {r.id for r, f in rows}
    if history and len(rows) <= limit:
        # Show one latest past revision per additional lineage for the historical overlay.
        past = (
            select(Revision, Fact)
            .join(Fact, Fact.id == Revision.fact_id)
            .where(
                *recorded(Revision, ws.id, known),
                Fact.workspace_id == ws.id,
                Revision.valid_to <= valid,
            )
            .order_by(Fact.id, Revision.valid_to.desc(), Revision.id)
        )
        if filters.entity:
            past = past.where(Fact.entity_key == key(filters.entity))
        seen = {f.id for r, f in rows}
        for r, f in db.execute(past):
            if f.id not in seen:
                rows.append((r, f))
                seen.add(f.id)
                if len(rows) > limit:
                    break
    nodes = []
    entities = {}
    for rev in retrieval.describe(db, ws.id, rows[:limit], known):
        entity_id = str(uuid5(UUID(ws.id), rev.entity))
        entities[entity_id] = dict(id=entity_id, type="entity", label=rev.entity)
        nodes.append(
            dict(
                id=rev.fact_id,
                type="memory",
                label=f"{rev.entity}: {rev.value}",
                entity=rev.entity,
                entity_id=entity_id,
                predicate=rev.predicate,
                context=rev.context,
                state=rev.state
                if rev.id in active or rev.state in {"DISPUTED", "QUARANTINED"}
                else "HISTORICAL",
                historical_overlay=rev.id not in active,
                revision_id=rev.id,
                review_required=rev.review_required,
                evidence=rev.evidence,
            )
        )
    ids = {n["id"] for n in nodes}
    edges = [
        dict(
            id=e.id,
            source=e.from_fact_id,
            target=e.to_fact_id,
            kind=e.kind,
            evidence_id=e.provenance_evidence_id,
        )
        for e in edges_at(db, ws, known, valid)
        if {e.from_fact_id, e.to_fact_id} <= ids
    ]
    return dict(
        nodes=nodes,
        entities=list(entities.values()),
        edges=edges[: 4 * limit],
        truncated=len(rows) > limit or len(edges) > 4 * limit,
        clock_mode=ws.clock_mode,
        logical_now=from_micros(ws.simulated_now or utc_now()),
    )


def impact(db, ws, root, filters, limit):
    stmt, valid, known = retrieval.snapshot(ws, filters)
    contexts = {f.id: f.context_key for r, f in db.execute(stmt) if r.state != "QUARANTINED"}
    if root not in contexts:
        # A superseded prerequisite can still have live incoming dependency edges.
        historical = db.scalar(
            select(Fact)
            .join(Revision, Revision.fact_id == Fact.id)
            .where(
                Fact.workspace_id == ws.id,
                Fact.id == root,
                *recorded(Revision, ws.id, known),
                Revision.valid_to <= valid,
                Revision.state != "QUARANTINED",
            )
            .limit(1)
        )
        if historical is None:
            raise ApiError(404, "FACT_NOT_FOUND", "Fact unavailable at this snapshot.")
        contexts[root] = historical.context_key
    items = downstream(reverse_graph(edges_at(db, ws, known, valid), contexts, valid), [root])
    return dict(root_id=root, items=items[:limit], total=len(items), truncated=len(items) > limit)


def conflicts(db, ws, state, limit, offset):
    stmt = (
        select(Conflict, Event)
        .join(Event, Event.id == Conflict.event_id)
        .where(Conflict.workspace_id == ws.id, Event.workspace_id == ws.id)
    )
    if state:
        stmt = stmt.where(Conflict.state == state)
    items = []
    for c, e in db.execute(
        stmt.order_by(Conflict.created_at.desc(), Conflict.id).offset(offset).limit(limit)
    ):
        rows = db.execute(
            select(Revision, Fact)
            .join(Fact, Fact.id == Revision.fact_id)
            .where(
                Fact.workspace_id == ws.id,
                Revision.workspace_id == ws.id,
                Revision.id.in_([c.old_revision_id, c.incoming_revision_id]),
            )
        ).all()
        revisions = {r.id: r for r in retrieval.describe(db, ws.id, rows, e.created_at)}
        items.append(
            dict(
                id=c.id,
                state=c.state,
                old=revisions[c.old_revision_id],
                incoming=revisions[c.incoming_revision_id],
                event=result(e),
            )
        )
    return dict(items=items, limit=limit, offset=offset)
