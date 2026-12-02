from hashlib import sha256

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.database.journey import catalog
from app.main import create_app

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def test_journey_isolated_idempotent_and_original_preserved(tmp_path):
    app = create_app(
        Settings(
            _env_file=None,
            db_path=tmp_path / "test.db",
            neural_enabled=False,
            llm_provider="disabled",
        )
    )
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app), base_url="http://test") as client,
    ):
        assert (await client.get("/api/project-journey")).status_code == 401
        original = (await client.post("/api/session")).json()
        journey = (await client.post("/api/session/project-journey")).json()
        assert journey["workspace_id"] != original["workspace_id"]
        assert journey["clock_mode"] == "REAL"
        again = (await client.post("/api/session/project-journey")).json()
        assert again["workspace_id"] == journey["workspace_id"]
        items = (await client.get("/api/memories")).json()["items"]
        assert len(items) == len(catalog()["claims"])
        provider = next(x for x in items if x["entity"] == "provider routing")
        assert provider["evidence"][0]["source_label"].startswith("Project snapshot fixture")
        assert provider["valid_from"] is None
        impact = (await client.get("/api/impact/" + provider["fact_id"])).json()
        assert impact["total"] == 3
        assert sorted(x["depth"] for x in impact["items"]) == [1, 1, 2]
        filters = dict(entity="Provider routing", predicate="uses_runtime", context="global")
        answer = (await client.post("/api/query", json={"filters": filters})).json()
        assert answer["status"] == "ANSWER" and answer["facts"][0]["value"] == "Python"
        before = (
            await client.post("/api/query", json={"filters": {**filters, "known_at": "2020-01-01"}})
        ).json()
        assert before["status"] == "ABSTAIN"
        unknown = (
            await client.post("/api/query", json={"filters": {"entity": "Unknown host"}})
        ).json()
        assert unknown["status"] == "ABSTAIN"
        quote = "Hypothetical: Provider routing uses Ruby 3.3."
        body = dict(
            input_text=quote,
            idempotency_key="hypothetical",
            claim=dict(
                entity="Provider routing",
                predicate="uses_runtime",
                value="Ruby 3.3",
                context={"environment": "global"},
                evidence_quote=quote,
            ),
        )
        first = (await client.post("/api/memories/ingest", json=body)).json()
        assert first["action"] == "QUARANTINE"
        assert (await client.post("/api/memories/ingest", json=body)).json() == first
        assert (await client.get("/api/evaluation")).json()["status"] == "complete"
        comparison = (await client.get("/api/evaluation/project-comparison")).json()
        assert comparison["status"] in {"not_run", "available"}
        assert (
            await client.post(
                "/api/demo/event",
                json={"event_key": "verified_migration", "idempotency_key": "not-this-fixture"},
            )
        ).status_code == 409
        restored = (await client.post("/api/session/infrastructure")).json()
        assert restored["workspace_id"] == original["workspace_id"]
        assert (await client.get("/api/memories")).json()["total"] == 3
        assert (await client.get("/api/impact/" + provider["fact_id"])).status_code == 404


async def test_journey_capacity_and_origin(tmp_path):
    app = create_app(
        Settings(
            _env_file=None,
            db_path=tmp_path / "test.db",
            neural_enabled=False,
            llm_provider="disabled",
            max_workspace_facts=3,
            app_env="production",
            app_origin="https://test",
        )
    )
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app), base_url="https://test") as client,
    ):
        assert (await client.post("/api/session/project-journey")).status_code == 403
        assert (
            await client.post("/api/session/project-journey", headers={"Origin": "https://test"})
        ).status_code == 429


def test_journey_evidence_integrity():
    data = catalog()
    assert len({r["id"] for r in data["records"]}) == len(data["records"])
    for record in data["records"]:
        assert sha256(record["quote"].encode()).hexdigest() == record["evidence_sha256"]
        assert ":\\" not in record["quote"]
