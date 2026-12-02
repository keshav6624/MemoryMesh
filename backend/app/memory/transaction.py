from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.errors import ApiError
from app.database.models import Workspace
from app.database.sessions import TOKEN_FORMAT, token_hash


@contextmanager
def workspace_transaction(
    engine: Engine, cookie: str | None, *, write: bool
) -> Iterator[tuple[Session, Workspace]]:
    if not cookie or not TOKEN_FORMAT.fullmatch(cookie):
        raise ApiError(401, "SESSION_INVALID", "A valid workspace session is required.")
    with Session(engine) as db, db.begin():
        # sqlite3 legacy mode needs an explicit BEGIN for repeatable reads too.
        db.connection().exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
        workspace = db.scalar(
            select(Workspace).where(
                Workspace.session_token_hash == token_hash(cookie), Workspace.expires_at > utc_now()
            )
        )
        if workspace is None:
            raise ApiError(401, "SESSION_INVALID", "This workspace session is no longer valid.")
        yield db, workspace
