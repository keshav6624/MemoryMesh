import asyncio
import json
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient, ReadTimeout
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.models import (
    Conflict,
    Edge,
    Event,
    Evidence,
    Fact,
    Revision,
    RevisionEvidence,
    Source,
    Telemetry,
    Workspace,
)
from app.intelligence.provider import Provider
from app.main import create_app
from app.memory.demo import FixtureEvent
from app.memory.ingestion import apply_fixture
from app.memory.transaction import workspace_transaction

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def world(tmp_path):
    app = create_app(Settings(_env_file=None, app_env="test", db_path=tmp_path / "m1.db"))
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://localhost",
        ) as client,
    ):
        assert (await client.post("/api/session")).status_code == 200
        yield client, app


def body(
    entity="Server A",
    value="Python 3.12",
    environment="prod",
    start="2026-11-01",
    end=None,
    predicate="uses_runtime",
    quote=None,
    **extra,
):
    quote = quote or f"{entity} uses {value} in {environment}."
    return {
        "claim": {
            "entity": entity,
            "predicate": predicate,
            "context": {"environment": environment},
            "value": value,
            "valid_from": start,
            "valid_to": end,
            "intent": "ASSERT",
            "evidence_quote": quote,
        },
        "input_text": quote,
        "idempotency_key": str(uuid4()),
        **extra,
    }


async def post(client, path, data):
    response = await client.post("/api/" + path, json=data)
    assert response.status_code == 200, response.text
    return response.json()


async def event(client, name):
    return await post(client, "demo/event", {"event_key": name, "idempotency_key": str(uuid4())})


async def fetch(client, entity="Server A", context="prod", **extra):
    filters = {"entity": entity, **extra}
    if context is not None:
        filters["context"] = context
    return await post(client, "query", {"filters": filters})


def values(result):
    return [r["value"] for r in result["facts"]]


async def test_trusted_migration_boundaries_and_provenance(world):
    c, _ = world
    decision = await event(c, "verified_migration")
    assert decision["action"] == "SUPERSEDE" and decision["nli"] is None
    assert values(await fetch(c)) == ["Python 3.12"]
    for valid, known, expected in [
        ("2026-11-24T23:59:59.999999Z", "2026-11-28", "Python 3.10"),
        ("2026-11-25", "2026-11-28", "Python 3.12"),
        ("2026-11-26", "2026-11-27T23:59:59.999999Z", "Python 3.10"),
        ("2026-11-26", "2026-11-28", "Python 3.12"),
    ]:
        result = await fetch(c, valid_at=valid, known_at=known)
        assert values(result) == [expected]
        assert result["cited_revision_ids"] == [result["facts"][0]["id"]]
        assert result["facts"][0]["evidence"][0]["authority"] == 3
    assert values(await fetch(c, known_at="2026-11-27")) == ["Python 3.10"]
    old = (await c.get("/api/memories/" + decision["old_revision_ids"][0])).json()
    assert old["revision"]["tx_to"] == "2026-11-28T00:00:00Z"
    assert old["revision"]["valid_to"] is None
    assert old["events"][-1]["event_id"] == decision["event_id"]
    assert old["events"][-1]["observed_at"] != old["events"][-1]["recorded_at"]


async def test_quarantine_preserves_answer_and_records_conflict(world):
    c, app = world
    decision = await event(c, "untrusted_conflict")
    assert decision["action"] == "QUARANTINE"
    assert values(await fetch(c)) == ["Python 3.10"]
    listed = (await c.get("/api/memories", params={"state": "QUARANTINED"})).json()
    assert listed["total"] == 1
    assert listed["items"][0]["evidence"][0]["authority"] == 0
    with Session(app.state.engine) as db:
        conflict = db.scalars(select(Conflict)).one()
        assert (conflict.event_id, conflict.state) == (decision["event_id"], "QUARANTINED")
    repeated = await post(c, "memories/ingest", body(value="Python 3.9", start="2026-11-30"))
    assert repeated["action"] == "MERGE"
    held = (await c.get("/api/memories/" + repeated["new_revision_ids"][0])).json()
    assert held["revision"]["state"] == "QUARANTINED"
    assert [item["authority"] for item in held["evidence"]] == [0, 0]
    assert values(await fetch(c)) == ["Python 3.10"]


async def test_contexts_coexist_and_unknown_scope_requires_review(world):
    c, _ = world
    assert (await post(c, "memories/ingest", body(environment="staging")))["action"] == "COEXIST"
    assert values(await fetch(c, context="staging")) == ["Python 3.12"]
    assert values(await fetch(c)) == ["Python 3.10"]
    result = await fetch(c, context=None)
    assert result["status"] == "REVIEW" and result["answer"] is None
    assert (await fetch(c, context={"environment": "prod", "scope": "ops"}))["status"] == "ABSTAIN"


async def test_correction_preserves_previous_belief_and_both_remainders(world):
    c, app = world
    migration = await event(c, "verified_migration")
    correction = FixtureEvent(
        "2026-12-02",
        "Python 3.11",
        "2026-11-20",
        "Correction: Server A used Python 3.11 in prod from Nov 20 until Nov 23.",
        intent="CORRECT",
        end="2026-11-23",
    )
    # Server-owned integration fixture exercises the same transaction as the public demo catalog.
    with workspace_transaction(app.state.engine, c.cookies["mm_session"], write=True) as (db, ws):
        change = apply_fixture(db, ws, correction, "bounded_correction", "correction-once", 500)
    assert change.action == "MODIFY" and len(change.new_revision_ids) == 3
    for day, known, expected in [
        ("2026-11-19", "2026-12-02", "Python 3.10"),
        ("2026-11-20", "2026-11-25", "Python 3.10"),
        ("2026-11-22", "2026-12-01", "Python 3.10"),
        ("2026-11-20", "2026-12-02", "Python 3.11"),
        ("2026-11-23", "2026-12-02", "Python 3.10"),
        ("2026-11-25", "2026-12-02", "Python 3.12"),
    ]:
        assert values(await fetch(c, valid_at=day, known_at=known)) == [expected]
    assert len(change.affected) == 2
    for valid, known, status in [
        ("2026-11-20", "2026-12-01", "ANSWER"),
        ("2026-11-20", "2026-12-02", "REVIEW"),
        ("2026-11-23", "2026-12-02", "ANSWER"),
    ]:
        assert (await fetch(c, "job c", valid_at=valid, known_at=known))["status"] == status
    corrected = (await fetch(c, valid_at="2026-11-21"))["facts"][0]
    old = (await c.get("/api/memories/" + migration["old_revision_ids"][0])).json()
    assert corrected["fact_id"] == old["revision"]["fact_id"]
    assert corrected["evidence"][0]["exact_quote"] == correction.quote


async def test_dispute_and_group_arbitration(world):
    c, _ = world
    assert (await event(c, "equal_authority_dispute"))["action"] == "DISPUTE"
    result = await fetch(c)
    assert result["status"] == "ABSTAIN" and result["answer"] is None
    assert {r["value"] for r in result["disputed"]} == {"Python 3.10", "Python 3.11"}
    assert all(r["evidence"] for r in result["disputed"])
    assert values(await fetch(c, valid_at="2026-12-01")) == ["Python 3.10"]
    weak = await post(c, "memories/ingest", body(value="Python 3.7"))
    assert weak["action"] == "QUARANTINE" and len(weak["old_revision_ids"]) == 2


async def test_duplicate_merge_is_copy_on_write(world):
    c, _ = world
    before = (await fetch(c))["facts"][0]
    decision = await post(c, "memories/ingest", body(value="Python 3.10"))
    assert decision["action"] == "MERGE"
    after = (await fetch(c))["facts"][0]
    assert after["fact_id"] == before["fact_id"] and after["id"] != before["id"]
    details = (await c.get("/api/memories/" + after["id"])).json()
    assert sorted(e["authority"] for e in details["revision"]["evidence"]) == [0, 3]
    snapshot = await c.get(
        "/api/memories", params={"entity": "Server A", "known_at": before["tx_from"]}
    )
    row = snapshot.json()["items"][0]
    assert row["id"] == before["id"] and len(row["evidence"]) == 1 and row["tx_to"] is None


async def test_merge_on_either_side_preserves_dispute_and_evidence_at_cutoff(world):
    client, app = world
    dispute = await event(client, "equal_authority_dispute")
    before = await fetch(client)
    assert before["status"] == "ABSTAIN"
    for row in before["disputed"]:
        original = row["evidence"][0]
        duplicate = body(value=row["value"], start=row["valid_from"])
        merged = await post(client, "memories/ingest", duplicate)
        assert merged["action"] == "MERGE" and merged["old_revision_ids"] == [row["id"]]
        revision = (await client.get("/api/memories/" + merged["new_revision_ids"][0])).json()
        assert revision["revision"]["state"] == row["state"]
        assert revision["revision"]["fact_id"] == row["fact_id"]
        assert [(e["source_id"], e["authority"]) for e in revision["evidence"][:1]] == [
            (original["source_id"], 3)
        ]
        assert [e["authority"] for e in revision["evidence"]] == [3, 0]
        assert revision["evidence"][1]["source_kind"] == "UNVERIFIED"
        after = await fetch(client)
        assert after["status"] == "ABSTAIN" and after["answer"] is None
        assert {r["value"] for r in after["disputed"]} == {"Python 3.10", "Python 3.11"}
    historical = await client.get(
        "/api/memories",
        params={"entity": "Server A", "valid_at": "2026-12-02", "known_at": "2026-12-02"},
    )
    saved = {row["id"]: row["evidence"] for row in historical.json()["items"]}
    assert saved == {row["id"]: row["evidence"] for row in before["disputed"]}
    with Session(app.state.engine) as db:
        record = db.scalars(select(Conflict)).one()
        assert (record.event_id, record.state) == (dispute["event_id"], "OPEN")


async def test_exclusive_values_in_snapshot_abstain_even_without_a_dispute_marker(world):
    client, app = world
    dispute = await event(client, "equal_authority_dispute")
    # Model a persisted snapshot with a missing dispute marker in this temporary DB.
    with Session(app.state.engine) as db, db.begin():
        db.execute(
            update(Revision)
            .where(Revision.id == dispute["new_revision_ids"][0])
            .values(state="ACTIVE")
        )
    overlapping = await fetch(client)
    assert overlapping["status"] == "ABSTAIN" and overlapping["answer"] is None
    assert overlapping["cited_revision_ids"] == []
    assert {r["value"] for r in overlapping["disputed"]} == {"Python 3.10", "Python 3.11"}
    assert values(await fetch(client, valid_at="2026-12-01")) == ["Python 3.10"]


async def test_future_unknown_review_and_missing(world):
    c, app = world
    await post(c, "memories/ingest", body(entity="Future", start="2026-12-01"))
    assert (await fetch(c, "Future"))["status"] == "ABSTAIN"
    assert values(await fetch(c, "Future", valid_at="2026-12-01")) == ["Python 3.12"]
    unknown = await post(c, "memories/ingest", body(entity="Unknown", start=None))
    assert values(await fetch(c, "Unknown")) == ["Python 3.12"]
    assert (await fetch(c, "Unknown", valid_at="2026-11-01"))["status"] == "ABSTAIN"
    with Session(app.state.engine) as db, db.begin():
        db.execute(
            update(Revision)
            .where(Revision.id == unknown["new_revision_ids"][0])
            .values(review_required=True)
        )
    reviewed = await fetch(c, "Unknown")
    assert reviewed["status"] == "REVIEW" and reviewed["facts"][0]["evidence"]


async def test_dispute_blocks_only_overlapping_valid_segment(world):
    c, _ = world
    await post(c, "memories/ingest", body(entity="Partial", end="2026-11-20"))
    decision = await post(
        c, "memories/ingest", body(entity="Partial", value="Python 3.9", start="2026-11-10")
    )
    assert decision["action"] == "DISPUTE"
    assert (await fetch(c, "Partial", valid_at="2026-11-19"))["status"] == "ABSTAIN"
    assert values(await fetch(c, "Partial", valid_at="2026-11-20")) == ["Python 3.9"]


async def test_idempotency_serializes_writes_and_rejects_changed_payload(world):
    c, app = world
    data = body(entity="Lamp")
    first, second = await asyncio.gather(*(post(c, "memories/ingest", data) for _ in range(2)))
    assert first == second
    changed = body(entity="Door", idempotency_key=data["idempotency_key"])
    assert (await c.post("/api/memories/ingest", json=changed)).status_code == 409
    assert (await fetch(c, "Door"))["status"] == "ABSTAIN"
    demo = {"event_key": "verified_migration", "idempotency_key": "migration-once"}
    a, b = await asyncio.gather(*(post(c, "demo/event", demo) for _ in range(2)))
    assert a == b and a["action"] == "SUPERSEDE"
    assert (
        await c.post("/api/demo/event", json={**demo, "idempotency_key": "different"})
    ).status_code == 409
    with Session(app.state.engine) as db:
        # Three seed events, one manual ACCEPT and one fixture SUPERSEDE.
        assert db.scalar(select(func.count()).select_from(Event)) == 5
        assert db.scalar(select(func.count()).select_from(Evidence)) == 5
        assert len(a["affected"]) == 2
        # Two dependents each acquire a pre-change prefix and a review segment.
        assert db.scalar(select(func.count()).select_from(Revision)) == 10
        assert db.scalar(select(func.count()).select_from(Fact)) == 5
        assert (
            db.scalar(select(func.count()).select_from(Edge).where(Edge.kind == "SUPERSEDES")) == 1
        )


async def test_isolation_and_authority_are_server_owned(world):
    first, app = world
    data = body(entity="Private")
    created = await post(first, "memories/ingest", data)
    async with AsyncClient(transport=ASGITransport(app=app), base_url=first.base_url) as second:
        assert (await second.post("/api/memories/ingest", json=data)).status_code == 401
        assert (await second.get("/api/memories")).status_code == 401
        other = await second.post("/api/session")
        assert other.status_code == 200
        assert (await fetch(second, "Private"))["status"] == "ABSTAIN"
        assert (
            await second.get("/api/memories/" + created["new_revision_ids"][0])
        ).status_code == 404
        for extra in ({"workspace_id": "foreign"}, {"authority": 3}, {"recorded_at": "1999-01-01"}):
            assert (
                await second.post("/api/memories/ingest", json={**data, **extra})
            ).status_code == 422
        assert (await post(second, "memories/ingest", data))["event_id"] != created["event_id"]
        assert (
            await second.post(
                "/api/demo/event",
                json={
                    "event_key": "verified_migration",
                    "idempotency_key": "x",
                    "claim": data["claim"],
                },
            )
        ).status_code == 422
        await event(second, "verified_migration")
        assert values(await fetch(first)) == ["Python 3.10"]


async def test_validation_reject_audit_and_provider_fallback(world):
    c, app = world
    invalid = body()
    invalid["claim"]["evidence_quote"] = "absent"
    for payload in (invalid, body(predicate="unknown"), body(end="2026-10-31")):
        response = await c.post("/api/memories/ingest", json=payload)
        assert response.status_code == 422 and response.json()["error"]["code"] == "INVALID_CLAIM"
    assert (await c.post("/api/query", json={"filters": {"valid_at": "bad"}})).status_code == 422
    with Session(app.state.engine) as db:
        assert db.scalar(select(func.count()).select_from(Event)) == 3
    rejected = await post(c, "memories/ingest", body(predicate="depends_on"))
    assert rejected["action"] == "REJECT" and rejected["new_revision_ids"] == []
    with Session(app.state.engine) as db:
        assert db.scalar(select(func.count()).select_from(Event)) == 4
    assert (await c.post("/api/query", content=b"x" * 16385)).status_code == 413
    question = await post(c, "query", {"question": "which version?", "generate": True})
    assert question["status"] == "REVIEW" and not question["answer"]
    structured = await post(
        c, "query", {"question": "runtime?", "filters": {"entity": "Server A"}, "generate": True}
    )
    assert (
        structured["provider"] == "deterministic"
        and "GENERATION_UNAVAILABLE" in structured["trace"]
    )


async def test_rollback_restores_entire_snapshot_and_clock(world):
    c, app = world

    def counts():
        with Session(app.state.engine) as db:
            return [
                db.scalar(select(func.count()).select_from(t))
                for t in (Fact, Revision, Evidence, Source, Event, Conflict, RevisionEvidence, Edge)
            ] + [db.scalar(select(Workspace.simulated_now))]

    before = counts()
    with app.state.engine.begin() as conn:
        conn.exec_driver_sql(
            "CREATE TRIGGER test_abort BEFORE INSERT ON events "
            "BEGIN SELECT RAISE(ABORT, 'test fault'); END"
        )
    payload = {"event_key": "verified_migration", "idempotency_key": "rollback"}
    assert (await c.post("/api/demo/event", json=payload)).status_code == 503
    assert counts() == before
    assert values(await fetch(c)) == ["Python 3.10"]
    with app.state.engine.begin() as conn:
        conn.exec_driver_sql("DROP TRIGGER test_abort")
    assert (await post(c, "demo/event", payload))["action"] == "SUPERSEDE"


async def test_bounded_update_does_not_invent_recurrence(world):
    c, app = world
    update_event = FixtureEvent(
        "2026-11-10",
        "Python 3.12",
        "2026-11-15",
        "Server A migrated to Python 3.12 for the 15-20 Nov window.",
        intent="UPDATE",
        end="2026-11-20",
    )
    with workspace_transaction(app.state.engine, c.cookies["mm_session"], write=True) as (db, ws):
        decision = apply_fixture(db, ws, update_event, "bounded_update", "bounded", 500)
    assert decision.action == "SUPERSEDE"
    assert values(await fetch(c)) == ["Python 3.10"]
    assert values(await fetch(c, valid_at="2026-11-15")) == ["Python 3.12"]
    assert (await fetch(c, valid_at="2026-11-20"))["status"] == "ABSTAIN"


async def test_bounded_supersession_keeps_supported_remainders_and_prior_snapshot(world):
    client, app = world
    original = await post(
        client, "memories/ingest", body(value="Python 3.8", environment="staging", end="2026-11-30")
    )
    incoming = FixtureEvent(
        "2026-11-28",
        "Python 3.9",
        "2026-11-15",
        "Server A migrated to Python 3.9 in staging for November 15–20.",
        environment="staging",
        intent="UPDATE",
        end="2026-11-20",
    )
    with workspace_transaction(app.state.engine, client.cookies["mm_session"], write=True) as (
        db,
        ws,
    ):
        change = apply_fixture(db, ws, incoming, "bounded-update", "bounded-update", 500)
    assert change.action == "SUPERSEDE" and len(change.new_revision_ids) == 3
    old = (await client.get("/api/memories/" + original["new_revision_ids"][0])).json()["revision"]
    for valid, expected in [
        ("2026-11-14T23:59:59.999999Z", "Python 3.8"),
        ("2026-11-15", "Python 3.9"),
        ("2026-11-19T23:59:59.999999Z", "Python 3.9"),
        ("2026-11-20", "Python 3.8"),
        ("2026-11-29T23:59:59.999999Z", "Python 3.8"),
    ]:
        result = await fetch(client, context="staging", valid_at=valid, known_at="2026-11-28")
        assert values(result) == [expected]
        fact = result["facts"][0]
        if expected == "Python 3.8":
            assert fact["fact_id"] == old["fact_id"] and fact["evidence"] == old["evidence"]
        else:
            assert fact["fact_id"] != old["fact_id"] and fact["evidence"][0]["authority"] == 3
    assert (await fetch(client, context="staging", valid_at="2026-11-30"))["status"] == "ABSTAIN"
    before = await fetch(
        client, context="staging", valid_at="2026-11-16", known_at="2026-11-27T23:59:59.999999Z"
    )
    assert (
        before["facts"][0]["id"] == old["id"] and before["facts"][0]["evidence"] == old["evidence"]
    )


async def test_trusted_update_cannot_decide_between_multiple_incumbents(world):
    client, app = world
    await event(client, "equal_authority_dispute")
    update_event = FixtureEvent(
        "2026-12-03",
        "Python 3.13",
        "2026-12-02",
        "Server A migrated to Python 3.13 in prod.",
        intent="UPDATE",
    )
    with workspace_transaction(app.state.engine, client.cookies["mm_session"], write=True) as (
        db,
        ws,
    ):
        change = apply_fixture(db, ws, update_event, "third-runtime", "third-runtime", 500)
    assert change.action == "DISPUTE" and len(change.old_revision_ids) == 2
    result = await fetch(client)
    assert result["status"] == "ABSTAIN" and result["answer"] is None
    assert {r["value"] for r in result["disputed"]} == {"Python 3.10", "Python 3.11", "Python 3.13"}
    assert values(await fetch(client, valid_at="2026-12-01")) == ["Python 3.10"]


async def test_multivalue_and_disjoint_intervals(world):
    c, _ = world
    one = body(predicate="has_installed_runtime")
    two = body(value="Python 3.11", predicate="has_installed_runtime")
    assert (await post(c, "memories/ingest", one))["action"] == "ACCEPT"
    assert (await post(c, "memories/ingest", two))["action"] == "COEXIST"
    found = await fetch(c, predicate="has_installed_runtime")
    assert found["status"] == "ANSWER" and set(values(found)) == {"Python 3.11", "Python 3.12"}
    await post(c, "memories/ingest", body(entity="Rotation", end="2026-11-08"))
    independent = await post(
        c, "memories/ingest", body(entity="Rotation", value="Python 3.9", start="2026-11-08")
    )
    assert independent["action"] == "COEXIST" and "NON_OVERLAP" in independent["reason_codes"]


async def test_catalog_replay_and_pagination(world):
    c, _ = world
    await event(c, "verified_migration")
    await event(c, "untrusted_conflict")
    assert (await event(c, "staging_runtime"))["action"] == "COEXIST"
    assert values(await fetch(c, context="staging")) == ["Python 3.10"]
    page = (await c.get("/api/memories", params={"limit": 1, "offset": 1})).json()
    assert len(page["items"]) == 1 and page["total"] == 5 and page["limit"] == 1
    assert (await c.get("/api/memories", params={"limit": 101})).status_code == 422
    assert (await c.get("/api/memories", params={"workspace_id": "other"})).status_code == 422
    assert (
        await c.post(
            "/api/demo/event",
            json={"event_key": "bounded_correction", "idempotency_key": "invalid"},
        )
    ).status_code == 422


async def test_public_bounded_correction_carries_only_public_authority(world):
    client, _ = world
    data = body(
        value="Python 3.8",
        start="2026-11-20",
        end="2026-11-23",
        quote="Correction: Server A used Python 3.8 in prod for this window.",
    )
    data["claim"]["intent"] = "CORRECT"
    rejected = await client.post(
        "/api/demo/event",
        json={
            "event_key": "bounded_correction",
            "idempotency_key": data["idempotency_key"],
        },
    )
    assert rejected.status_code == 422
    decision = await post(client, "memories/ingest", data)
    assert decision["action"] == "QUARANTINE"
    detail = (await client.get("/api/memories/" + decision["new_revision_ids"][0])).json()
    assert detail["evidence"][0]["authority"] == 0 and not detail["evidence"][0]["simulated"]
    assert values(await fetch(client, valid_at="2026-11-21")) == ["Python 3.10"]


async def test_origin_and_chunked_body_limit(tmp_path):
    origin = "https://memorymesh.example"
    app = create_app(
        Settings(app_env="production", app_origin=origin, db_path=tmp_path / "origin.db")
    )
    async with (
        app.router.lifespan_context(app),
        AsyncClient(base_url=origin, transport=ASGITransport(app=app)) as client,
    ):
        assert (await client.post("/api/session", headers={"origin": origin})).status_code == 200
        for path, data in [
            ("memories/ingest", body()),
            ("query", {}),
            ("demo/event", {"event_key": "verified_migration", "idempotency_key": "event"}),
        ]:
            assert (
                await client.post(
                    "/api/" + path, json=data, headers={"Origin": "https://other.example"}
                )
            ).status_code == 403

        async def chunks():
            yield b"x" * 9000
            yield b"x" * 8000

        assert (
            await client.post("/api/query", headers={"origin": origin}, content=chunks())
        ).status_code == 413


async def test_fact_quota_is_atomic_and_allows_evidence_merge(tmp_path):
    app = create_app(Settings(app_env="test", db_path=tmp_path / "quota.db", max_workspace_facts=3))
    async with (
        app.router.lifespan_context(app),
        AsyncClient(base_url="http://localhost", transport=ASGITransport(app=app)) as client,
    ):
        await client.post("/api/session")
        capped = await client.post("/api/memories/ingest", json=body(entity="New"))
        assert capped.status_code == 429
        assert (await post(client, "memories/ingest", body(value="Python 3.10")))[
            "action"
        ] == "MERGE"
        with Session(app.state.engine) as db:
            assert db.scalar(select(func.count()).select_from(Evidence)) == 4


async def test_unknown_dispute_abstains_on_current_query(world):
    client, _ = world
    await post(client, "memories/ingest", body(entity="Uncertain"))
    claim = body(entity="Uncertain", value="Python 3.7", start=None, end="2026-11-05")
    assert (await post(client, "memories/ingest", claim))["action"] == "DISPUTE"
    assert (await fetch(client, "Uncertain"))["status"] == "ABSTAIN"
    assert values(await fetch(client, "Uncertain", valid_at="2026-11-06")) == ["Python 3.12"]


async def test_independent_concurrent_writes_preserve_both_claims(world):
    client, _ = world
    decisions = await asyncio.gather(
        *(
            post(client, "memories/ingest", body(entity="Parallel", value=value))
            for value in ("Python 3.10", "Python 3.12")
        )
    )
    assert {d["action"] for d in decisions} == {"ACCEPT", "DISPUTE"}
    result = await fetch(client, "Parallel")
    assert result["status"] == "ABSTAIN"
    assert {r["value"] for r in result["disputed"]} == {"Python 3.10", "Python 3.12"}
    assert result["disputed"][0]["tx_from"] != result["disputed"][1]["tx_from"]


async def test_query_without_supporting_evidence_cannot_answer(world):
    client, app = world
    before = await fetch(client)
    rid = before["cited_revision_ids"][0]
    with Session(app.state.engine) as db, db.begin():
        db.execute(delete(RevisionEvidence).where(RevisionEvidence.revision_id == rid))
    after = await fetch(client)
    assert after["status"] == "ABSTAIN" and after["answer"] is None
    assert after["facts"] == [] and after["cited_revision_ids"] == []
    assert "NO_VALID_EVIDENCE" in after["trace"]
    assert any(item.startswith("KNOWN_AT=") for item in after["trace"])


async def test_mutation_edges_connect_fact_lineages_and_original_evidence(world):
    client, app = world
    migrated = await event(client, "verified_migration")
    quarantined = await event(client, "untrusted_conflict")
    disputed = await event(client, "equal_authority_dispute")
    with Session(app.state.engine) as db:
        for decision, kind in [
            (migrated, "SUPERSEDES"),
            (quarantined, "CONTRADICTS"),
            (disputed, "CONTRADICTS"),
        ]:
            audit = db.get(Event, decision["event_id"])
            link = db.scalars(
                select(Edge).where(Edge.provenance_evidence_id == audit.incoming_evidence_id)
            ).one()
            incoming = db.get(Revision, decision["new_revision_ids"][-1])
            prior = db.get(Revision, decision["old_revision_ids"][0])
            assert (link.kind, link.from_fact_id, link.to_fact_id) == (
                kind,
                incoming.fact_id,
                prior.fact_id,
            )
            assert (link.tx_from, link.valid_from) == (audit.created_at, incoming.valid_from)


async def test_generation_receives_only_authorized_temporal_evidence(world, monkeypatch):
    client, app = world
    await event(client, "verified_migration")
    await event(client, "untrusted_conflict")
    captured = []

    async def foreign_citation(system, data, schema, **options):
        captured.extend(data["evidence"])
        return schema(answer="Unsupported answer", cited_revision_ids=["foreign-id"]), {}

    monkeypatch.setattr(app.state.provider, "structured", foreign_citation)
    args = dict(
        filters=dict(
            entity="Server A", context="prod", valid_at="2026-11-26", known_at="2026-11-27"
        ),
        generate=True,
    )
    result = await post(client, "query", args)
    assert result["status"] == "ANSWER" and result["provider"] == "deterministic"
    assert "INVALID_GENERATED_CITATIONS_OR_TEXT" in result["trace"]
    assert len(captured) == 1 and "3.10" in captured[0]["quote"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url=client.base_url) as other:
        await other.post("/api/session")
        await post(other, "query", args)
    assert len(captured) == 2 and captured[0]["id"] != captured[1]["id"]
    await event(client, "equal_authority_dispute")
    uncertain = await post(
        client, "query", {"filters": {"entity": "Server A", "context": "prod"}, "generate": True}
    )
    assert uncertain["status"] == "ABSTAIN" and len(captured) == 2


async def test_semantic_candidates_respect_visibility_and_scope(world, monkeypatch):
    client, app = world
    await post(client, "memories/ingest", body(entity="Historical", end="2026-12-01"))
    await event(client, "verified_migration")
    await event(client, "untrusted_conflict")
    await event(client, "staging_runtime")
    candidates = []

    def rank(question, items):
        candidates.extend(text for _, text in items)
        return {rid: 0.8 if "server a" in text else 0.2 for rid, text in items}

    monkeypatch.setattr(app.state.neural, "similarities", rank)
    result = await post(
        client, "query", {"question": "Which interpreter?", "filters": {"context": "prod"}}
    )
    assert result["status"] == "ANSWER" and len(result["facts"]) == 1
    assert result["facts"][0]["value"] == "Python 3.12"
    assert all("staging" not in t and "historical" not in t and "3.9" not in t for t in candidates)


async def test_empty_extraction_and_outage_preserve_memory_and_structured_input(world, monkeypatch):
    client, app = world
    submission = body(entity="Exporter", value="Lua 5.4")
    before = (await client.get("/api/memories")).json()
    response = await client.post("/api/memories/extract", json={"text": submission["input_text"]})
    assert response.status_code == 503

    async def empty(system, data, schema, **options):
        return schema(claims=[], warnings=[]), {}

    monkeypatch.setattr(app.state.provider, "structured", empty)
    result = await post(client, "memories/extract", {"text": submission["input_text"]})
    assert result["claims"] == [] and "structured input" in result["warnings"][-1]
    assert (await client.get("/api/memories")).json() == before
    assert (await post(client, "memories/ingest", submission))["action"] in {"ACCEPT", "COEXIST"}
    saved = await fetch(client, entity="Exporter")
    assert values(saved) == ["Lua 5.4"] and saved["facts"][0]["evidence"][0]["authority"] == 0


async def test_extracted_claim_requires_separate_reviewed_submission(world, monkeypatch):
    client, app = world
    text = "The compiler on Atlas requires Java 21 in staging."
    submission = body(
        entity="Java",
        value="Java 21",
        environment="staging",
        predicate="requires_runtime",
        quote=text,
        start=None,
    )

    async def wrong_subject(system, data, schema, **opts):
        return schema(claims=[submission["claim"]], warnings=[]), {}

    monkeypatch.setattr(app.state.provider, "structured", wrong_subject)
    before = (await client.get("/api/memories")).json()
    preview = await post(client, "memories/extract", {"text": text})
    assert preview["claims"][0]["entity"] == "Java"
    assert (await client.post("/api/memories/ingest", json=preview)).status_code == 422
    assert (await client.get("/api/memories")).json() == before
    reviewed = {**preview["claims"][0], "entity": "The compiler on Atlas"}
    invalid = {**reviewed, "evidence_quote": "Absent quote"}
    assert (
        await client.post("/api/memories/ingest", json={**submission, "claim": invalid})
    ).status_code == 422
    assert (await client.get("/api/memories")).json() == before
    await post(client, "memories/ingest", {**submission, "claim": reviewed})
    saved = await fetch(client, entity=reviewed["entity"], context="staging")
    assert values(saved) == ["Java 21"] and saved["facts"][0]["evidence"][0]["authority"] == 0


async def test_graph_at_both_cutoffs_and_workspace_boundary(world):
    c, app = world
    initial = (await c.get("/api/graph")).json()
    assert initial == (await c.get("/api/graph")).json()
    names = {n["entity"]: n["id"] for n in initial["nodes"]}
    root, service, job = [names[k] for k in ("server a", "service b", "job c")]
    assert {(e["source"], e["target"]) for e in initial["edges"]} == {
        (job, service),
        (service, root),
    }
    assert all(e["evidence_id"] for e in initial["edges"])
    assert (await c.get("/api/impact/" + root, params={"known_at": "2026-11-01"})).json()[
        "total"
    ] == 0
    before = (await c.get("/api/graph", params={"known_at": "2020-01-01"})).json()
    assert before["nodes"] == before["edges"] == []
    assert (await c.get("/api/graph", params={"workspace_id": "forged"})).status_code == 422
    assert (await c.get("/api/graph", params={"limit": 1})).json()["truncated"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url=c.base_url) as other:
        assert (await other.get("/api/graph")).status_code == 401
        await other.post("/api/session")
        assert (await other.get("/api/impact/" + root)).status_code == 404
        assert not set(names.values()).intersection(
            n["id"] for n in (await other.get("/api/graph")).json()["nodes"]
        )
    changed = await event(c, "verified_migration")
    assert changed["affected"] == [service, job]
    assert [i["path"] for i in changed["impact_paths"]] == [[root, service], [root, service, job]]
    current = (await c.get("/api/graph")).json()
    assert root not in {n["id"] for n in current["nodes"]}
    overlay = (await c.get("/api/graph", params={"include_history": "true"})).json()
    assert any(n["id"] == root and n["state"] == "HISTORICAL" for n in overlay["nodes"])
    assert (await c.get("/api/impact/" + root)).json()["total"] == 2
    assert (await c.get("/api/impact/" + job)).json()["total"] == 0
    old = (
        await c.get("/api/graph", params={"valid_at": "2026-11-26", "known_at": "2026-11-27"})
    ).json()
    assert not any(n["review_required"] for n in old["nodes"])
    assert (await event(c, "untrusted_conflict"))["affected"] == []
    conflicts = (await c.get("/api/conflicts", params={"state": "QUARANTINED"})).json()["items"]
    assert len(conflicts) == 1 and conflicts[0]["incoming"]["state"] == "QUARANTINED"


async def test_graph_dispute_propagates_once_without_changing_values(world):
    c, _ = world
    payload = dict(event_key="equal_authority_dispute", idempotency_key="dispute-once")
    change = await post(c, "demo/event", payload)
    assert len(change["affected"]) == 2
    job = await fetch(c, "job c")
    assert job["status"] == "REVIEW" and values(job) == ["Python 3.10"]
    assert change == await post(c, "demo/event", payload)


async def test_graph_path_requires_simultaneous_dependency_intervals(world):
    client, app = world
    nodes = (await client.get("/api/graph")).json()["nodes"]
    names = {n["entity"]: n["id"] for n in nodes}
    from app.core.claims import instant

    with workspace_transaction(app.state.engine, client.cookies["mm_session"], write=True) as (
        db,
        ws,
    ):
        # At the second edge's start, the first edge has already expired.
        for edge in db.scalars(select(Edge).where(Edge.workspace_id == ws.id)):
            if edge.from_fact_id == names["service b"]:
                edge.valid_to = instant("2026-11-27")
            else:
                edge.valid_from = instant("2026-11-27")
    app.state.settings.max_graph_nodes = 1
    change = await event(client, "verified_migration")
    assert change["affected"] == [names["service b"]]
    for day, status in [
        ("2026-11-24", "ANSWER"),
        ("2026-11-25", "REVIEW"),
        ("2026-11-27", "ANSWER"),
    ]:
        assert (await fetch(client, "service b", valid_at=day))["status"] == status
        assert (await fetch(client, "job c", valid_at=day))["status"] == "ANSWER"


async def test_graph_display_cap_and_public_dependency_rejection(world):
    client, app = world
    initial = (await client.get("/api/graph")).json()
    root = next(n["id"] for n in initial["nodes"] if n["entity"] == "server a")
    app.state.settings.max_graph_nodes = 1
    preview = (await client.get("/api/impact/" + root)).json()
    assert preview["total"] == 2 and len(preview["items"]) == 1 and preview["truncated"]
    fake = await post(client, "memories/ingest", body(predicate="depends_on"))
    assert fake["action"] == "REJECT" and fake["affected"] == []
    duplicate = await post(client, "memories/ingest", body(value="Python 3.10"))
    assert duplicate["action"] == "MERGE" and duplicate["affected"] == []
    assert len((await event(client, "verified_migration"))["affected"]) == 2


async def test_graph_edge_recorded_cutoff_with_visible_endpoints(world):
    c, app = world
    nodes = (await c.get("/api/graph")).json()["nodes"]
    names = {n["entity"]: n["id"] for n in nodes}
    from app.core.claims import instant

    with workspace_transaction(app.state.engine, c.cookies["mm_session"], write=True) as (db, ws):
        edge = db.scalars(
            select(Edge).where(Edge.workspace_id == ws.id, Edge.from_fact_id == names["job c"])
        ).one()
        edge.tx_from = instant("2026-11-28")
    for known, count in [("2026-11-27", 1), ("2026-11-28", 2)]:
        params = {"known_at": known, "valid_at": "2026-11-26"}
        graph = (await c.get("/api/graph", params=params)).json()
        assert len(graph["nodes"]) == 3 and len(graph["edges"]) == count
        impact = (await c.get("/api/impact/" + names["server a"], params=params)).json()
        assert impact["total"] == count


async def test_evaluation_report_is_session_scoped_and_absent_until_run(
    world, monkeypatch, tmp_path
):
    from app.api import memory

    client, app = world
    report = tmp_path / "benchmark.json"
    monkeypatch.setattr(memory, "EVALUATION_REPORT", report)
    async with AsyncClient(transport=ASGITransport(app=app), base_url=client.base_url) as foreign:
        assert (await foreign.get("/api/evaluation")).status_code == 401
    assert (await client.get("/api/evaluation")).json() == {"status": "not_run"}
    report.write_text('{"split":"dev"}', encoding="utf-8")
    assert (await client.get("/api/evaluation")).status_code == 503


async def test_hybrid_query_reports_actual_provider_and_persists_telemetry(world, monkeypatch):
    client, app = world
    app.state.provider = Provider(
        Settings(
            _env_file=None, llm_provider="groq", groq_api_key="test-only", llm_fallback_enabled=True
        )
    )

    async def groq(*args):
        raise ReadTimeout("test timeout")

    async def ollama(route, messages, schema, tokens):
        evidence = json.loads(messages[-1]["content"])["evidence"][0]
        answer = schema(answer=evidence["line"], cited_revision_ids=[evidence["id"]])
        return answer.model_dump_json(), {"prompt_eval_count": 7, "eval_count": 3}

    monkeypatch.setattr(app.state.provider, "groq", groq)
    monkeypatch.setattr(app.state.provider, "ollama", ollama)
    response = await client.post(
        "/api/query",
        json={"filters": {"entity": "Server A", "context": "prod"}, "generate": True},
        headers={"X-MM-Cloud-Consent": "true"},
    )
    assert response.status_code == 200
    result = response.json()
    assert (result["status"], result["provider"]) == ("ANSWER", "ollama")
    assert result["inference"]["fallback_reason"] == "PROVIDER_TIMEOUT"
    assert result["cited_revision_ids"]
    health = (await client.get("/api/health")).json()
    assert health["llm"] == "ready" and health["status"] == "degraded"
    assert health["last_successful_provider"] == "ollama"
    assert [route["status"] for route in health["providers"]] == ["unavailable", "ready"]
    with Session(app.state.engine) as db:
        records = {row.operation: row for row in db.scalars(select(Telemetry))}
        assert records["Answer:groq"].outcome == "provider_timeout"
        local = records["Answer:ollama"]
        assert local.outcome == "schema_valid:PROVIDER_TIMEOUT" and local.model_id == "llama3.2:3b"
        assert (local.input_tokens, local.output_tokens) == (7, 3)
        assert db.scalar(select(func.count()).select_from(Event)) == 3
