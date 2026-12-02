import json
from dataclasses import replace
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.arbitration import Candidate, Decision, arbitrate
from app.core.claims import Claim, instant
from app.core.clock import utc_now
from app.core.errors import ApiError
from app.database.fixtures import FIXTURE_ID
from app.database.models import (
    Conflict,
    Edge,
    Event,
    Evidence,
    Fact,
    Revision,
    RevisionEvidence,
    Source,
    Workspace,
)
from app.graph.engine import propagate
from app.memory.demo import FixtureEvent
from app.schemas.memory import Ingest, Resolution


def digest(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def uid() -> str:
    return str(uuid4())


def result(event: Event) -> Resolution:
    return Resolution(
        action=event.action,
        affected=[i["fact_id"] for i in event.impacted],
        impact_paths=event.impacted,
        nli=event.nli,
        event_id=event.id,
        reason_codes=event.reason_codes,
        new_revision_ids=event.new_revision_ids,
        old_revision_ids=event.old_revision_ids,
    )


def candidates(db: Session, owner: str, claim: Claim) -> list[Candidate]:
    rows = db.execute(
        select(Revision, Fact.context_key, func.max(Source.authority))
        .join(Fact, Fact.id == Revision.fact_id)
        .join(RevisionEvidence, RevisionEvidence.revision_id == Revision.id)
        .join(Evidence, Evidence.id == RevisionEvidence.evidence_id)
        .join(Source, Source.id == Evidence.source_id)
        .where(
            *(
                table.workspace_id == owner
                for table in (Revision, Fact, RevisionEvidence, Evidence, Source)
            ),
            Revision.tx_to.is_(None),
            Fact.entity_key == claim.entity,
            Fact.predicate == claim.predicate,
        )
        .group_by(Revision.id)
        .order_by(Revision.id)
    )
    return [
        Candidate(
            r.id,
            r.fact_id,
            context,
            r.value_key,
            r.valid_from,
            r.valid_to,
            r.state,
            authority,
            r.review_required,
        )
        for r, context, authority in rows
    ]


def source(db: Session, owner: str, verified: bool, simulated: bool, timestamp: int) -> Source:
    kind = "SIMULATED_FIXTURE" if verified else "UNVERIFIED"
    record = db.scalar(
        select(Source)
        .where(Source.workspace_id == owner, Source.kind == kind, Source.simulated == simulated)
        .limit(1)
    )
    if record is None:
        record = Source(
            id=uid(),
            workspace_id=owner,
            kind=kind,
            authority=3 if verified else 0,
            label="Simulated infrastructure records"
            if verified
            else ("Simulated unverified report" if simulated else "Unverified user input"),
            simulated=simulated,
            created_at=timestamp,
        )
        db.add(record)
        db.flush()
    return record


class RevisionWriter:
    def __init__(self, db: Session, owner: str, timestamp: int, evidence: Evidence):
        self.db = db
        self.owner = owner
        self.time = timestamp
        self.evidence = evidence
        self.created: list[str] = []

    def insert(
        self,
        *,
        fact: str,
        display: str,
        value: str,
        start: int | None,
        end: int | None,
        precision: str,
        state: str,
        previous: str | None,
        links: list[str],
        review: bool = False,
    ) -> str:
        revision = Revision(
            id=uid(),
            workspace_id=self.owner,
            fact_id=fact,
            value_text=display,
            value_key=value,
            valid_from=start,
            valid_to=end,
            valid_precision=precision,
            tx_from=self.time,
            state=state,
            supersedes_revision_id=previous,
            review_required=review,
        )
        self.db.add(revision)
        self.db.flush()
        self.db.add_all(
            [
                RevisionEvidence(workspace_id=self.owner, revision_id=revision.id, evidence_id=ev)
                for ev in links
            ]
        )
        self.created.append(revision.id)
        return revision.id

    def replace(self, decision: Decision, claim: Claim) -> str:
        target = decision.targets[0]
        old = self.db.scalars(
            select(Revision).where(Revision.workspace_id == self.owner, Revision.id == target.id)
        ).one()
        prior_links = list(
            self.db.scalars(
                select(RevisionEvidence.evidence_id).where(
                    RevisionEvidence.workspace_id == self.owner,
                    RevisionEvidence.revision_id == old.id,
                )
            )
        )
        self.db.execute(
            update(Revision)
            .where(Revision.workspace_id == self.owner, Revision.id == old.id)
            .values(tx_to=self.time)
        )

        def copy(
            start: int | None, end: int | None, state: str, precision: str, links: list[str]
        ) -> str:
            return self.insert(
                fact=old.fact_id,
                display=old.value_text,
                value=old.value_key,
                start=start,
                end=end,
                state=state,
                precision=precision,
                previous=old.id,
                links=links,
                review=old.review_required,
            )

        if decision.action == "MERGE":
            if len(prior_links) >= 64:
                raise ApiError(429, "EVIDENCE_LIMIT", "Revision evidence limit reached.")
            return copy(
                old.valid_from,
                old.valid_to,
                old.state,
                old.valid_precision,
                [*prior_links, self.evidence.id],
            )
        if old.valid_from is not None and claim.start is not None and old.valid_from < claim.start:
            copy(
                old.valid_from,
                claim.start,
                "HISTORICAL" if claim.start <= self.time else "ACTIVE",
                old.valid_precision,
                prior_links,
            )
        # A bounded correction changes just its specified window. For an UPDATE,
        # only a previously explicit end supports a return to the prior value.
        if (
            claim.end is not None
            and (old.valid_to is None or claim.end < old.valid_to)
            and (decision.action == "MODIFY" or old.valid_to is not None)
        ):
            copy(claim.end, old.valid_to, old.state, claim.end_precision, prior_links)
        fact = old.fact_id if decision.action == "MODIFY" else self.new_fact(claim)
        if decision.action == "SUPERSEDE":
            self.link(fact, target.fact_id, "SUPERSEDES", claim.start, claim.end)
        return self.incoming(claim, fact, "ACTIVE", previous=old.id)

    def link(self, fact: str, previous: str, kind: str, start: int | None, end: int | None) -> None:
        self.db.add(
            Edge(
                id=uid(),
                workspace_id=self.owner,
                from_fact_id=fact,
                to_fact_id=previous,
                kind=kind,
                valid_from=start,
                valid_to=end,
                tx_from=self.time,
                provenance_evidence_id=self.evidence.id,
            )
        )

    def link_contradictions(self, fact: str, claim: Claim, targets: tuple[Candidate, ...]) -> None:
        for old in targets:
            if claim.value != old.value:
                start = max((t for t in (claim.start, old.start) if t is not None), default=None)
                end = min((t for t in (claim.end, old.end) if t is not None), default=None)
                self.link(fact, old.fact_id, "CONTRADICTS", start, end)

    def new_fact(self, claim: Claim) -> str:
        fact = Fact(
            id=uid(),
            workspace_id=self.owner,
            entity_key=claim.entity,
            predicate=claim.predicate,
            context_key=claim.context,
            created_at=self.time,
        )
        self.db.add(fact)
        self.db.flush()
        return fact.id

    def incoming(
        self, claim: Claim, fact: str, state: str, previous: str | None = None, *, review=False
    ) -> str:
        if state == "ACTIVE" and claim.end is not None and claim.end <= self.time:
            state = "HISTORICAL"
        return self.insert(
            fact=fact,
            display=claim.display,
            value=claim.value,
            start=claim.start,
            end=claim.end,
            precision=claim.precision,
            state=state,
            previous=previous,
            review=review,
            links=[self.evidence.id],
        )

    def dispute(self, claim: Claim, targets: tuple[Candidate, ...]) -> list[tuple[str, str]]:
        fact = self.new_fact(claim)
        self.link_contradictions(fact, claim, targets)
        if claim.start is None:
            rid = self.incoming(claim, fact, "DISPUTED")
            return [(old.id, rid) for old in targets]

        # Union the contested spans before writing. Each old revision contributes
        # one conflict link even when many competitors cover the same instant.
        windows: list[tuple[int, int | None, list[str]]] = []
        for old in sorted(targets, key=lambda c: claim.start if c.start is None else c.start):
            start = claim.start if old.start is None else max(claim.start, old.start)
            end = min((t for t in (claim.end, old.end) if t is not None), default=None)
            if windows:
                left, right, ids = windows[-1]
                if right is None or start <= right:
                    ids.append(old.id)
                    windows[-1] = (
                        left,
                        None if right is None or end is None else max(right, end),
                        ids,
                    )
                    continue
            windows.append((start, end, [old.id]))

        def piece(start: int, end: int | None, state: str) -> str:
            precision = claim.precision if start == claim.start else "instant"
            return self.incoming(
                replace(claim, start=start, end=end, precision=precision), fact, state
            )

        cursor = claim.start
        pairs: list[tuple[str, str]] = []
        for start, end, ids in windows:
            if cursor < start:
                piece(cursor, start, "ACTIVE")
            rid = piece(start, end, "DISPUTED")
            pairs.extend((old_id, rid) for old_id in ids)
            if end is None:
                return pairs
            cursor = end
        if claim.end is None or cursor < claim.end:
            piece(cursor, claim.end, "ACTIVE")
        return pairs


def ingest(
    db: Session, ws: Workspace, body: Ingest, *, fact_limit: int, assessment=None
) -> Resolution:
    return _commit_request(db, ws, body, fact_limit, None, None, assessment)


def apply_fixture(
    db: Session,
    ws: Workspace,
    event: FixtureEvent,
    event_key: str,
    idempotency_key: str,
    fact_limit: int,
    assessment=None,
) -> Resolution:
    body = Ingest(claim=event.proposal(), input_text=event.quote, idempotency_key=idempotency_key)
    return _commit_request(db, ws, body, fact_limit, event, event_key, assessment)


def _commit_request(
    db: Session,
    ws: Workspace,
    body: Ingest,
    fact_limit: int,
    fixture: FixtureEvent | None,
    fixture_key: str | None,
    assessment=None,
) -> Resolution:
    owner = ws.id
    request_hash = digest(
        json.dumps(
            [fixture_key, body.model_dump(exclude={"idempotency_key"})],
            sort_keys=True,
            ensure_ascii=True,
        )
    )
    prior = db.scalar(
        select(Event).where(
            Event.workspace_id == owner, Event.idempotency_key == body.idempotency_key
        )
    )
    if prior:
        if prior.request_hash != request_hash:
            raise ApiError(409, "IDEMPOTENCY_CONFLICT", "Key already used for a different request.")
        return result(prior)
    try:
        claim = body.claim.normalized(body.input_text)
    except (ValueError, OverflowError) as exc:
        raise ApiError(422, "INVALID_CLAIM", str(exc)) from exc
    observed = utc_now()
    last = db.scalar(select(func.max(Event.created_at)).where(Event.workspace_id == owner))
    latest = max(last or 0, ws.simulated_now or 0)
    nli = assessment[1] if assessment and assessment[0] == last else None
    if fixture:
        timestamp = instant(fixture.recorded)
        if (
            ws.fixture_id != FIXTURE_ID
            or ws.clock_mode != "SIMULATED"
            or timestamp is None
            or timestamp <= latest
        ):
            raise ApiError(409, "FIXTURE_CLOCK", "Fixture event is past or already applied.")
    else:
        timestamp = latest + 1 if ws.clock_mode == "SIMULATED" else max(observed, latest + 1)
    if (
        db.scalar(select(func.count()).select_from(Event).where(Event.workspace_id == owner))
        >= fact_limit * 4
    ):
        raise ApiError(429, "EVENT_LIMIT", "Workspace audit event limit reached.")
    src = source(db, owner, bool(fixture and fixture.verified), fixture is not None, timestamp)
    decision = arbitrate(claim, src.authority, candidates(db, owner, claim))
    ev = Evidence(
        id=uid(),
        workspace_id=owner,
        source_id=src.id,
        exact_quote=claim.quote,
        input_text=body.input_text,
        input_hash=digest(body.input_text),
        recorded_at=timestamp,
    )
    db.add(ev)
    db.flush()
    writer = RevisionWriter(db, owner, timestamp, ev)
    if decision.action not in {"MERGE", "MODIFY", "REJECT"}:
        if (
            db.scalar(select(func.count()).select_from(Fact).where(Fact.workspace_id == owner))
            >= fact_limit
        ):
            raise ApiError(429, "FACT_LIMIT", "Workspace fact limit reached.")
    conflicts = []
    review = bool(
        nli
        and decision.action in {"ACCEPT", "COEXIST"}
        and any(pair["semantic_review"] for pair in nli["pairs"])
    )
    if decision.action in {"MERGE", "SUPERSEDE", "MODIFY"}:
        writer.replace(decision, claim)
    elif decision.action == "DISPUTE":
        conflicts = writer.dispute(claim, decision.targets)
    elif decision.action != "REJECT":
        state = "QUARANTINED" if decision.action == "QUARANTINE" else "ACTIVE"
        fact = writer.new_fact(claim)
        rid = writer.incoming(claim, fact, state, review=review)
        if decision.action == "QUARANTINE":
            writer.link_contradictions(fact, claim, decision.targets)
            conflicts = [(c.id, rid) for c in decision.targets]
    impacted = propagate(RevisionWriter(db, owner, timestamp, ev), decision, claim)
    event = Event(
        id=uid(),
        workspace_id=owner,
        idempotency_key=body.idempotency_key,
        request_hash=request_hash,
        action=decision.action,
        reason_codes=[
            decision.reason,
            "NLI_OBSERVED" if nli else "NLI_UNAVAILABLE",
            *(["NEEDS_REVIEW"] if review else []),
        ],
        incoming_evidence_id=ev.id,
        old_revision_ids=[c.id for c in decision.targets],
        new_revision_ids=writer.created,
        nli=nli,
        impacted=impacted,
        created_at=timestamp,
        observed_at=observed,
    )
    db.add(event)
    db.flush()
    if decision.action in {"DISPUTE", "QUARANTINE"}:
        db.add_all(
            [
                Conflict(
                    id=uid(),
                    workspace_id=owner,
                    event_id=event.id,
                    old_revision_id=old,
                    incoming_revision_id=new,
                    created_at=timestamp,
                    state="OPEN" if decision.action == "DISPUTE" else "QUARANTINED",
                )
                for old, new in conflicts
            ]
        )
    if ws.clock_mode == "SIMULATED":
        db.execute(update(Workspace).where(Workspace.id == owner).values(simulated_now=timestamp))
    return result(event)
