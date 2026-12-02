"""Workspace-local temporal dependency projections."""

from collections import defaultdict, deque

import networkx as nx
from sqlalchemy import or_, select

from app.core.clock import from_micros
from app.database.models import Edge, Fact, Revision, RevisionEvidence

KINDS = {"DEPENDS_ON", "DERIVED_FROM"}
LOW, HIGH = -(2**63), 2**63 - 1


def bounds(row):
    return (
        LOW if row.valid_from is None else row.valid_from,
        HIGH if row.valid_to is None else row.valid_to,
    )


def recorded(table, owner, known):
    return (
        table.workspace_id == owner,
        table.tx_from <= known,
        or_(table.tx_to.is_(None), table.tx_to > known),
    )


def reverse_graph(edges, contexts, valid):
    graph = nx.DiGraph()
    for edge in edges:
        a, b = edge.from_fact_id, edge.to_fact_id
        if (
            edge.kind in KINDS
            and a in contexts
            and b in contexts
            and contexts[a] == contexts[b]
            and bounds(edge)[0] <= valid < bounds(edge)[1]
        ):
            graph.add_edge(b, a)
    return graph


def downstream(graph, roots):
    parents = dict.fromkeys(sorted(roots))
    queue = deque(parents)
    items = []
    while queue:
        node = queue.popleft()
        for child in sorted(graph.successors(node)) if node in graph else ():
            if child in parents:
                continue
            queue.append(child)
            parents[child] = node
            path = [child]
            while parents[path[-1]] is not None:
                path.append(parents[path[-1]])
            items.append(
                dict(
                    fact_id=child,
                    depth=len(path) - 1,
                    path=path[::-1],
                    reason_code="PREREQUISITE_CHANGED",
                )
            )
    return items


def mark_windows(writer, old, windows):
    links = writer.db.scalars(
        select(RevisionEvidence.evidence_id).where(
            RevisionEvidence.workspace_id == writer.owner, RevisionEvidence.revision_id == old.id
        )
    ).all()
    old.tx_to = writer.time
    cursor, stop = bounds(old)
    pieces = []
    for left, right in windows:
        if cursor < left:
            pieces.append((cursor, left, False))
        pieces.append((left, right, True))
        cursor = right
    if cursor < stop:
        pieces.append((cursor, stop, False))
    for left, right, review in pieces:
        writer.insert(
            fact=old.fact_id,
            display=old.value_text,
            value=old.value_key,
            start=None if left == LOW else left,
            end=None if right == HIGH else right,
            precision=old.valid_precision if left == bounds(old)[0] else "instant",
            state=old.state,
            previous=old.id,
            links=links,
            review=review,
        )


def propagate(writer, decision, claim):
    if decision.action not in {"SUPERSEDE", "MODIFY", "DISPUTE"}:
        return []
    known = writer.time - 1
    db, owner = writer.db, writer.owner
    edges = db.scalars(
        select(Edge).where(*recorded(Edge, owner, known), Edge.kind.in_(KINDS))
    ).all()
    roots = {target.fact_id for target in decision.targets}
    if not any(e.to_fact_id in roots for e in edges):
        return []
    rows = db.execute(
        select(Revision, Fact.context_key)
        .join(Fact, Fact.id == Revision.fact_id)
        .where(
            *recorded(Revision, owner, known),
            Fact.workspace_id == owner,
            Revision.state != "QUARANTINED",
            Fact.context_key == claim.context,
        )
    ).all()
    start = LOW if claim.start is None else claim.start
    end = HIGH if claim.end is None else claim.end
    if decision.action == "SUPERSEDE" and decision.targets[0].end is None:
        end = HIGH
    cuts = sorted(
        {start, end}
        | {t for row in [*(r for r, _ in rows), *edges] for t in bounds(row) if start < t < end}
    )
    spans = defaultdict(list)
    items = {}
    targets = {c.id for c in decision.targets}
    for left, right in zip(cuts, cuts[1:], strict=False):
        visible = [(r, ctx) for r, ctx in rows if bounds(r)[0] <= left < bounds(r)[1]]
        active_roots = {r.fact_id for r, _ in visible if r.id in targets}
        graph = reverse_graph(edges, {r.fact_id: ctx for r, ctx in visible}, left)
        ids = set()
        for item in downstream(graph, active_roots):
            fid = item["fact_id"]
            if fid in roots:
                continue
            ids.add(fid)
            if fid not in items or (item["depth"], item["path"]) < (
                items[fid]["depth"],
                items[fid]["path"],
            ):
                items[fid] = {
                    **item,
                    "valid_from": None if left == LOW else from_micros(left).isoformat(),
                    "valid_to": None if right == HIGH else from_micros(right).isoformat(),
                }
        for rev, _ in visible:
            if rev.fact_id in ids and not rev.review_required:
                windows = spans[rev.id]
                if windows and windows[-1][1] == left:
                    windows[-1] = (windows[-1][0], right)
                else:
                    windows.append((left, right))
    for old, _ in rows:
        if old.id in spans:
            mark_windows(writer, old, spans[old.id])
    return sorted(items.values(), key=lambda i: (i["depth"], i["fact_id"]))
