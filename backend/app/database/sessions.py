import re
from hashlib import sha256
from secrets import token_urlsafe
from uuid import uuid4

from sqlalchemy import Engine, func, insert, select, update

from app.core.clock import MICROS_PER_SECOND, from_micros, utc_now
from app.core.config import Settings
from app.core.errors import ApiError
from app.database.fixtures import FIXTURE_ID, FIXTURE_NOW, seed_infrastructure
from app.database.journey import JOURNEY_ID, catalog, seed_journey
from app.database.models import Workspace
from app.schemas.foundation import SessionSummary

SESSION_COOKIE = "mm_session"
TOKEN_FORMAT = re.compile(r"[A-Za-z0-9_-]{43}")


def token_hash(token: str) -> str:
    return sha256(token.encode("ascii")).hexdigest()


def open_session(
    engine: Engine, settings: Settings, cookie: str | None, fixture: str = FIXTURE_ID
) -> tuple[SessionSummary, str]:
    if cookie is not None and TOKEN_FORMAT.fullmatch(cookie) is None:
        raise ApiError(401, "SESSION_INVALID", "This workspace session is no longer valid.")

    table = Workspace.__table__
    with engine.begin() as connection:
        # Serialize the capacity check and fixture writes, including concurrent first visits.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        now = utc_now()
        ttl = settings.session_ttl_days * 86_400 * MICROS_PER_SECOND
        if cookie is not None:
            row = (
                connection.execute(
                    select(table).where(table.c.session_token_hash == token_hash(cookie))
                )
                .mappings()
                .one_or_none()
            )
            if row is None or row["expires_at"] <= now:
                raise ApiError(401, "SESSION_INVALID", "This workspace session is no longer valid.")
            workspace_id = row["id"]
            last_seen_at = max(now, row["last_seen_at"])
            expires = last_seen_at + ttl
            connection.execute(
                update(table)
                .where(table.c.id == workspace_id)
                .values(
                    last_seen_at=last_seen_at,
                    expires_at=expires,
                )
            )
            fixture_id = row["fixture_id"]
            clock_mode = row["clock_mode"]
            logical_now = row["simulated_now"] if clock_mode == "SIMULATED" else now
        else:
            if fixture == JOURNEY_ID and len(catalog()["claims"]) > settings.max_workspace_facts:
                raise ApiError(429, "FACT_LIMIT", "Project snapshot exceeds the workspace limit.")
            workspace_count = connection.execute(
                select(func.count()).select_from(table)
            ).scalar_one()
            if workspace_count >= settings.max_workspaces:
                raise ApiError(
                    429, "WORKSPACE_LIMIT", "This instance has reached its workspace limit."
                )
            cookie = token_urlsafe(32)
            workspace_id = str(uuid4())
            expires = now + ttl
            fixture_id = fixture
            clock_mode = "REAL" if fixture == JOURNEY_ID else "SIMULATED"
            logical_now = now if fixture == JOURNEY_ID else FIXTURE_NOW
            connection.execute(
                insert(table).values(
                    id=workspace_id,
                    session_token_hash=token_hash(cookie),
                    created_at=now,
                    last_seen_at=now,
                    expires_at=expires,
                    fixture_id=fixture_id,
                    clock_mode=clock_mode,
                    simulated_now=logical_now if clock_mode == "SIMULATED" else None,
                )
            )
            if fixture == JOURNEY_ID:
                seed_journey(connection, workspace_id, observed_at=now)
            else:
                seed_infrastructure(connection, workspace_id, observed_at=now)
        summary = SessionSummary(
            workspace_id=workspace_id,
            fixture_id=fixture_id,
            expires_at=from_micros(expires),
            clock_mode=clock_mode,
            logical_now=from_micros(logical_now),
        )
    return summary, cookie
