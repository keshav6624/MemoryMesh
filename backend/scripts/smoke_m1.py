"""Run the five G2 scenarios against loopback Uvicorn and a fresh temporary SQLite DB."""

import asyncio
import socket
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import uvicorn

from app.core.config import Settings
from app.main import create_app
from app.memory.demo import FixtureEvent
from app.memory.ingestion import apply_fixture
from app.memory.transaction import workspace_transaction


async def scenarios(client: httpx.AsyncClient, app) -> None:
    async def bootstrap() -> None:
        client.cookies.clear()
        (await client.post("/api/session")).raise_for_status()

    async def post(path: str, body: dict) -> dict:
        response = await client.post("/api/" + path, json=body)
        response.raise_for_status()
        return response.json()

    async def fixture(name: str) -> dict:
        return await post("demo/event", {"event_key": name, "idempotency_key": name})

    async def lookup(context: str | None = "prod", **times: str) -> dict:
        filters = {"entity": "Server A", "predicate": "uses_runtime", **times}
        if context:
            filters["context"] = context
        return await post("query", {"filters": filters})

    async def value(expected: str, **filters: str) -> str:
        response = await lookup(**filters)
        assert response["status"] == "ANSWER" and len(response["facts"]) == 1
        actual = response["facts"][0]["value"]
        assert actual == expected and response["cited_revision_ids"] == [response["facts"][0]["id"]]
        return actual

    health = (await client.get("/api/health")).raise_for_status().json()
    assert health["status"] == "degraded" and health["db"] == "ready"
    assert health["embedding"] == health["nli"] == "not_initialized" and health["llm"] == "disabled"
    print("Health: degraded | db ready | embedding and NLI not initialized | LLM disabled")
    await bootstrap()
    migration = await fixture("verified_migration")
    assert migration["action"] == "SUPERSEDE" and migration["nli"] is None
    current = await value("Python 3.12")
    then = await value("Python 3.10", valid_at="2026-11-26", known_at="2026-11-27")
    later = await value("Python 3.12", valid_at="2026-11-26", known_at="2026-11-28")
    rid = migration["new_revision_ids"][-1]
    evidence = (await client.get("/api/memories/" + rid)).raise_for_status().json()["evidence"][0]
    print(
        f"A {migration['action']} | current {current} | valid Nov 26, "
        f"known Nov 27 {then}, known Nov 28 {later}"
    )
    print("  Source:", evidence["source_label"], "|", evidence["exact_quote"])

    # This trusted correction is deliberately outside the four public fixture keys.
    correction = FixtureEvent(
        "2026-12-02",
        "Python 3.11",
        "2026-11-20",
        "Correction: Server A used Python 3.11 in prod from Nov 20 until Nov 23.",
        intent="CORRECT",
        end="2026-11-23",
    )
    with workspace_transaction(app.state.engine, client.cookies["mm_session"], write=True) as (
        db,
        ws,
    ):
        corrected = apply_fixture(
            db, ws, correction, "bounded_correction", "bounded-correction", 500
        )
    assert corrected.action == "MODIFY"
    before = await value("Python 3.10", valid_at="2026-11-21", known_at="2026-12-01")
    after = await value("Python 3.11", valid_at="2026-11-21", known_at="2026-12-02")
    tail = await value("Python 3.10", valid_at="2026-11-23", known_at="2026-12-02")
    print(
        f"D {corrected.action} | valid Nov 21, known Dec 1 {before}, "
        f"known Dec 2 {after} | Nov 23 {tail}"
    )

    await bootstrap()
    weak = await fixture("untrusted_conflict")
    assert weak["action"] == "QUARANTINE"
    held = (
        (await client.get("/api/memories", params={"state": "QUARANTINED"}))
        .raise_for_status()
        .json()
    )
    assert [r["value"] for r in held["items"]] == ["Python 3.9"]
    print(
        f"B {weak['action']}: held {held['items'][0]['value']} | "
        f"current {await value('Python 3.10')} | reasons {weak['reason_codes']}"
    )

    quote = "Server A uses Python 3.12 in staging."
    coexist = await post(
        "memories/ingest",
        {
            "claim": {
                "entity": "Server A",
                "predicate": "uses_runtime",
                "value": "Python 3.12",
                "context": {"environment": "staging"},
                "valid_from": "2026-11-01",
                "evidence_quote": quote,
            },
            "input_text": quote,
            "idempotency_key": "staging",
        },
    )
    ambiguous = await lookup(None)
    assert coexist["action"] == "COEXIST" and ambiguous["status"] == "REVIEW"
    prod = await value("Python 3.10")
    staging = await value("Python 3.12", context="staging")
    print(
        f"C {coexist['action']}: prod {prod}, staging {staging}, unspecified {ambiguous['status']}"
    )

    dispute = await fixture("equal_authority_dispute")
    answer = await lookup()
    assert (
        dispute["action"] == "DISPUTE"
        and answer["status"] == "ABSTAIN"
        and answer["answer"] is None
    )
    assert {r["value"] for r in answer["disputed"]} == {"Python 3.10", "Python 3.11"}
    print(
        f"E {dispute['action']}: {answer['status']}; competing values",
        sorted(r["value"] for r in answer["disputed"]),
    )


async def main() -> None:
    with TemporaryDirectory(prefix="memorymesh-g2-") as temp, socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        app = create_app(
            Settings(
                _env_file=None,
                db_path=Path(temp) / "m1.db",
                app_env="test",
                llm_provider="disabled",
                neural_enabled=False,
                max_workspace_facts=500,
            )
        )
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        serving = asyncio.create_task(server.serve(sockets=[listener]))
        try:
            async with asyncio.timeout(15):
                while not server.started:
                    if serving.done():
                        await serving
                        raise RuntimeError("Server exited before startup")
                    await asyncio.sleep(0.02)
            async with httpx.AsyncClient(
                base_url=f"http://127.0.0.1:{listener.getsockname()[1]}", trust_env=False
            ) as client:
                await scenarios(client, app)
        finally:
            server.should_exit = True
            await serving


if __name__ == "__main__":
    asyncio.run(main())
