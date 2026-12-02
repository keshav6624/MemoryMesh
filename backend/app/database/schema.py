from pathlib import Path

from sqlalchemy import URL, Engine, create_engine, event

from app.database.models import Base

SCHEMA_VERSION = 1


def make_engine(path: Path) -> Engine:
    engine = create_engine(URL.create("sqlite+pysqlite", database=str(path)))

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _record) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=5000")
        finally:
            cursor.close()

    return engine


def initialize_schema(engine: Engine) -> None:
    with engine.begin() as connection:
        journal = connection.exec_driver_sql("PRAGMA journal_mode=WAL").scalar_one()
        if journal != "wal":
            raise RuntimeError("SQLite WAL mode is required")
        # Python's sqlite3 legacy transaction mode does not start a transaction for DDL.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        version = connection.exec_driver_sql("PRAGMA user_version").scalar_one()
        if version == 0:
            Base.metadata.create_all(connection, checkfirst=False)
            connection.exec_driver_sql(f"PRAGMA user_version={SCHEMA_VERSION}")
        elif version != SCHEMA_VERSION:
            raise RuntimeError(f"Unsupported SQLite schema version {version}")
