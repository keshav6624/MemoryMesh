import sqlite3
from contextlib import asynccontextmanager, closing
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import insert, inspect, update
from sqlalchemy.exc import IntegrityError

from app.core.clock import to_micros, utc_now
from app.core.config import Settings
from app.database.models import Edge, Workspace
from app.database.schema import initialize_schema, make_engine
from app.main import create_app

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def database(tmp_path: Path) -> Path:
    return tmp_path / "memorymesh.db"


@asynccontextmanager
async def running_client(app: FastAPI, origin: str = "http://localhost"):
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url=origin) as client,
    ):
        yield client


def test_schema_migration_runs_twice_and_sets_pragmas(database: Path) -> None:
    engine = make_engine(database)
    try:
        initialize_schema(engine)
        initialize_schema(engine)
        assert set(inspect(engine).get_table_names()) == {
            "workspaces",
            "sources",
            "evidence",
            "facts",
            "revisions",
            "revision_evidence",
            "edges",
            "events",
            "conflicts",
            "telemetry",
        }
        with engine.connect() as connection:
            assert connection.exec_driver_sql("PRAGMA user_version").scalar_one() == 1
            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
            assert connection.exec_driver_sql("PRAGMA busy_timeout").scalar_one() == 5000
            assert connection.exec_driver_sql("PRAGMA journal_mode").scalar_one() == "wal"
            connection.exec_driver_sql("PRAGMA user_version=99")
        with pytest.raises(RuntimeError, match="Unsupported SQLite schema version 99"):
            initialize_schema(engine)
    finally:
        engine.dispose()


async def test_health_distinguishes_database_and_model_readiness(database: Path) -> None:
    settings = Settings(
        _env_file=None,
        db_path=database,
        llm_provider="groq",
        llm_model="openai/gpt-oss-20b",
        groq_api_key="test-only",
        llm_fallback_enabled=False,
    )
    app = create_app(settings)
    async with running_client(app) as client:
        response = await client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {
            "status": "degraded",
            "db": "ready",
            "embedding": "not_initialized",
            "nli": "not_initialized",
            "llm": "not_initialized",
            "mode": "groq",
            "providers": [
                {
                    "provider": "groq",
                    "model": "openai/gpt-oss-20b",
                    "status": "not_initialized",
                }
            ],
            "last_successful_provider": None,
        }
        assert "test-only" not in response.text

        with app.state.engine.begin() as connection:
            connection.exec_driver_sql("DROP TABLE edges")
        response = await client.get("/api/health")
        assert response.status_code == 503
        assert response.json()["db"] == "unavailable"


async def test_session_persists_across_restart_and_keeps_separate_fixtures(database: Path) -> None:
    settings = Settings(db_path=database)
    app = create_app(settings)
    async with running_client(app) as first, running_client(create_app(settings)) as second:
        before = utc_now()
        response = await first.post("/api/session")
        assert response.status_code == 200
        first_workspace = response.json()
        first_id = first_workspace["workspace_id"]
        token = first.cookies["mm_session"]
        assert len(token) == 43
        assert "httponly" in response.headers["set-cookie"].lower()
        assert "samesite=lax" in response.headers["set-cookie"].lower()
        assert token not in response.text
        assert response.headers["cache-control"] == "no-store"
        assert first_workspace["fixture_id"] == "infrastructure-v1"
        assert first_workspace["clock_mode"] == "SIMULATED"
        simulated_start = to_micros(datetime(2026, 11, 1, tzinfo=UTC))
        assert to_micros(datetime.fromisoformat(first_workspace["logical_now"])) == (
            simulated_start + 2
        )
        second_id = (await second.post("/api/session")).json()["workspace_id"]
        assert second_id != first_id

        with closing(sqlite3.connect(database)) as connection:
            assert connection.execute(
                "SELECT session_token_hash FROM workspaces WHERE id=?",
                (first_id,),
            ).fetchone() == (sha256(token.encode("ascii")).hexdigest(),)
            assert connection.execute(
                "SELECT kind, authority, simulated FROM sources WHERE workspace_id=?",
                (first_id,),
            ).fetchone() == ("SIMULATED_FIXTURE", 3, 1)
            assert connection.execute(
                """
                SELECT f.entity_key, r.value_text, r.valid_from, r.valid_to, r.tx_from, r.tx_to,
                       e.exact_quote, r.state
                FROM facts f
                JOIN revisions r ON r.workspace_id=f.workspace_id AND r.fact_id=f.id
                JOIN revision_evidence l ON l.workspace_id=r.workspace_id AND l.revision_id=r.id
                JOIN evidence e ON e.workspace_id=l.workspace_id AND e.id=l.evidence_id
                WHERE f.workspace_id=? AND f.entity_key='server a' AND f.context_key='prod'
                """,
                (first_id,),
            ).fetchone() == (
                "server a",
                "Python 3.10",
                simulated_start,
                None,
                simulated_start,
                None,
                "Server A uses Python 3.10 in prod.",
                "ACTIVE",
            )
            audit = connection.execute(
                "SELECT created_at, observed_at FROM events "
                "WHERE workspace_id=? ORDER BY created_at",
                (first_id,),
            ).fetchall()
            assert [recorded for recorded, _ in audit] == list(
                range(simulated_start, simulated_start + 3)
            )
            assert all(before <= observed <= utc_now() for _, observed in audit)
            assert connection.execute(
                "SELECT COUNT(*) FROM edges WHERE workspace_id=?",
                (first_id,),
            ).fetchone() == (2,)
            first_fact, second_fact = [
                connection.execute(
                    "SELECT id FROM facts WHERE workspace_id=? AND entity_key='server a'",
                    (owner,),
                ).fetchone()[0]
                for owner in (first_id, second_id)
            ]

        with pytest.raises(IntegrityError), app.state.engine.begin() as connection:
            connection.execute(
                insert(Edge).values(
                    id=first_fact,
                    workspace_id=first_id,
                    from_fact_id=first_fact,
                    to_fact_id=second_fact,
                    kind="DEPENDS_ON",
                    tx_from=simulated_start,
                )
            )

        with pytest.raises(IntegrityError), app.state.engine.begin() as connection:
            connection.exec_driver_sql(
                "UPDATE revisions SET valid_to=valid_from WHERE workspace_id=?",
                (first_id,),
            )

    async with running_client(create_app(settings)) as restarted:
        response = await restarted.post("/api/session", headers={"Cookie": f"mm_session={token}"})
        assert response.json()["workspace_id"] == first_id
        assert restarted.cookies["mm_session"] == token
        assert datetime.fromisoformat(response.json()["expires_at"]) >= datetime.fromisoformat(
            first_workspace["expires_at"]
        )
        with closing(sqlite3.connect(database)) as connection:
            assert connection.execute(
                "SELECT COUNT(*) FROM facts WHERE workspace_id=?",
                (first_id,),
            ).fetchone() == (3,)


async def test_expired_and_unknown_cookies_are_rejected_without_seeding(database: Path) -> None:
    app = create_app(Settings(db_path=database))
    async with running_client(app) as client:
        original = (await client.post("/api/session")).json()
        async with AsyncClient(transport=ASGITransport(app=app), base_url=client.base_url) as other:
            unknown = await other.post("/api/session", headers={"Cookie": "mm_session=" + "x" * 43})
            assert unknown.status_code == 401
            assert unknown.json()["error"]["code"] == "SESSION_INVALID"

        with app.state.engine.begin() as connection:
            yesterday = to_micros(datetime.now(UTC) - timedelta(days=1))
            connection.execute(
                update(Workspace).values(
                    created_at=yesterday - 2,
                    last_seen_at=yesterday - 1,
                    expires_at=yesterday,
                )
            )
        expired = await client.post("/api/session")
        assert expired.status_code == 401
        assert expired.json()["error"]["request_id"] == expired.headers["x-request-id"]
        assert "max-age=0" in expired.headers["set-cookie"].lower()
        replacement = await client.post("/api/session")
        assert replacement.status_code == 200
        assert replacement.json()["workspace_id"] != original["workspace_id"]


async def test_session_count_is_bounded_and_client_cannot_choose_workspace(database: Path) -> None:
    settings = Settings(db_path=database, max_workspaces=1)
    async with (
        running_client(create_app(settings)) as client,
        running_client(create_app(settings)) as another,
    ):
        unauthorized = await client.post("/api/session", json={"workspace_id": "anything"})
        assert unauthorized.status_code == 422
        assert (await client.post("/api/session")).status_code == 200
        assert (await client.post("/api/session")).status_code == 200
        capped = await another.post("/api/session")
        assert capped.status_code == 429
        assert capped.json()["error"]["code"] == "WORKSPACE_LIMIT"


async def test_session_and_fixture_rollback_together(database: Path) -> None:
    app = create_app(Settings(db_path=database))
    async with running_client(app) as client:
        with app.state.engine.begin() as connection:
            connection.exec_driver_sql(
                """
                CREATE TRIGGER fail_seed BEFORE INSERT ON edges
                BEGIN SELECT RAISE(ABORT, 'test-only edge failure'); END
                """
            )
        response = await client.post("/api/session")
        assert response.status_code == 503
        assert "test-only edge failure" not in response.text
        assert "set-cookie" not in response.headers
        with app.state.engine.begin() as connection:
            for table in ("workspaces", "sources", "evidence", "facts", "revisions", "events"):
                assert connection.exec_driver_sql(f"SELECT COUNT(*) FROM {table}").scalar_one() == 0
            connection.exec_driver_sql("DROP TRIGGER fail_seed")
        assert (await client.post("/api/session")).status_code == 200


async def test_production_validates_origin_and_issues_secure_cookie(database: Path) -> None:
    settings = Settings(
        db_path=database,
        app_env="production",
        app_origin="https://memorymesh.example",
        llm_provider="disabled",
    )
    async with running_client(create_app(settings), origin="https://memorymesh.example") as client:
        assert (await client.get("/api/health")).json()["llm"] == "disabled"
        assert (await client.post("/api/session")).status_code == 403
        rejected = await client.post("/api/session", headers={"Origin": "https://other.example"})
        assert rejected.status_code == 403
        response = await client.post(
            "/api/session",
            headers={"Origin": "https://memorymesh.example"},
        )
        assert response.status_code == 200
        assert "secure" in response.headers["set-cookie"].lower()
