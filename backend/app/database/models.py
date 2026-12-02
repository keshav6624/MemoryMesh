from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column
from sqlalchemy.types import JSON


class Base(DeclarativeBase):
    pass


class ScopedRow:
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))


class IdentifiedRow(ScopedRow):
    id: Mapped[str] = mapped_column(primary_key=True)

    @declared_attr.directive
    def __table_args__(cls):
        return (UniqueConstraint("workspace_id", "id"),)


def scoped_fk(column: str, table: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(["workspace_id", column], [f"{table}.workspace_id", f"{table}.id"])


def positive_interval(start: str, end: str) -> CheckConstraint:
    return CheckConstraint(f"{start} IS NULL OR {end} IS NULL OR {start} < {end}")


class Workspace(Base):
    __tablename__ = "workspaces"
    __table_args__ = (
        CheckConstraint(
            "(clock_mode = 'REAL' AND simulated_now IS NULL) OR "
            "(clock_mode = 'SIMULATED' AND simulated_now IS NOT NULL)"
        ),
        CheckConstraint("created_at <= last_seen_at AND last_seen_at < expires_at"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    session_token_hash: Mapped[str] = mapped_column(unique=True)
    created_at: Mapped[int] = mapped_column(BigInteger)
    last_seen_at: Mapped[int] = mapped_column(BigInteger)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    fixture_id: Mapped[str | None]
    clock_mode: Mapped[str]
    simulated_now: Mapped[int | None] = mapped_column(BigInteger)


class Source(IdentifiedRow, Base):
    __tablename__ = "sources"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id"),
        CheckConstraint(
            "kind IN ('UNVERIFIED', 'USER_ASSERTION', 'TRUSTED_DOCUMENT', 'SIMULATED_FIXTURE')"
        ),
        CheckConstraint("authority BETWEEN 0 AND 3"),
        CheckConstraint("authority < 3 OR (simulated AND kind = 'SIMULATED_FIXTURE')"),
    )

    kind: Mapped[str]
    authority: Mapped[int]
    label: Mapped[str]
    simulated: Mapped[bool] = mapped_column(Boolean(create_constraint=True))
    created_at: Mapped[int] = mapped_column(BigInteger)


class Evidence(IdentifiedRow, Base):
    __tablename__ = "evidence"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id"),
        scoped_fk("source_id", "sources"),
        CheckConstraint("length(input_text) BETWEEN 1 AND 8000"),
        CheckConstraint("length(exact_quote) BETWEEN 1 AND 1000"),
    )

    source_id: Mapped[str]
    exact_quote: Mapped[str]
    input_hash: Mapped[str]
    recorded_at: Mapped[int] = mapped_column(BigInteger)
    input_text: Mapped[str]


class Fact(IdentifiedRow, Base):
    __tablename__ = "facts"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id"),
        Index("ix_facts_slot", "workspace_id", "entity_key", "predicate", "context_key"),
    )

    entity_key: Mapped[str]
    predicate: Mapped[str]
    context_key: Mapped[str]
    created_at: Mapped[int] = mapped_column(BigInteger)


class Revision(IdentifiedRow, Base):
    __tablename__ = "revisions"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id"),
        scoped_fk("fact_id", "facts"),
        scoped_fk("supersedes_revision_id", "revisions"),
        positive_interval("valid_from", "valid_to"),
        positive_interval("tx_from", "tx_to"),
        CheckConstraint("state IN ('ACTIVE', 'HISTORICAL', 'DISPUTED', 'QUARANTINED')"),
        Index(
            "ix_revisions_snapshot", "workspace_id", "fact_id", "tx_to", "valid_from", "valid_to"
        ),
    )

    fact_id: Mapped[str]
    value_text: Mapped[str]
    value_key: Mapped[str]
    valid_from: Mapped[int | None] = mapped_column(BigInteger)
    valid_to: Mapped[int | None] = mapped_column(BigInteger)
    valid_precision: Mapped[str]
    tx_from: Mapped[int] = mapped_column(BigInteger)
    tx_to: Mapped[int | None] = mapped_column(BigInteger)
    state: Mapped[str]
    supersedes_revision_id: Mapped[str | None]
    embedding: Mapped[bytes | None] = mapped_column(LargeBinary)
    review_required: Mapped[bool] = mapped_column(Boolean(create_constraint=True))


class RevisionEvidence(ScopedRow, Base):
    __tablename__ = "revision_evidence"
    __table_args__ = (scoped_fk("revision_id", "revisions"), scoped_fk("evidence_id", "evidence"))

    revision_id: Mapped[str] = mapped_column(primary_key=True)
    evidence_id: Mapped[str] = mapped_column(primary_key=True)


class Edge(IdentifiedRow, Base):
    __tablename__ = "edges"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id"),
        scoped_fk("from_fact_id", "facts"),
        scoped_fk("to_fact_id", "facts"),
        scoped_fk("provenance_evidence_id", "evidence"),
        positive_interval("valid_from", "valid_to"),
        positive_interval("tx_from", "tx_to"),
        CheckConstraint(
            "kind IN ('DEPENDS_ON', 'DERIVED_FROM', 'SUPPORTS', 'CONTRADICTS', 'SUPERSEDES')"
        ),
        Index("ix_edges_inbound", "workspace_id", "to_fact_id", "kind", "tx_to"),
    )

    from_fact_id: Mapped[str]
    to_fact_id: Mapped[str]
    kind: Mapped[str]
    valid_from: Mapped[int | None] = mapped_column(BigInteger)
    valid_to: Mapped[int | None] = mapped_column(BigInteger)
    tx_from: Mapped[int] = mapped_column(BigInteger)
    tx_to: Mapped[int | None] = mapped_column(BigInteger)
    provenance_evidence_id: Mapped[str | None]


class Event(IdentifiedRow, Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id"),
        scoped_fk("incoming_evidence_id", "evidence"),
        Index("ix_events_idempotency", "workspace_id", "idempotency_key", unique=True),
        CheckConstraint(
            "action IN ('ACCEPT', 'MERGE', 'SUPERSEDE', 'MODIFY', 'COEXIST', "
            "'QUARANTINE', 'DISPUTE', 'REJECT')"
        ),
    )

    idempotency_key: Mapped[str]
    action: Mapped[str]
    reason_codes: Mapped[list[str]] = mapped_column(JSON)
    incoming_evidence_id: Mapped[str]
    old_revision_ids: Mapped[list[str]] = mapped_column(JSON)
    new_revision_ids: Mapped[list[str]] = mapped_column(JSON)
    nli: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    impacted: Mapped[list[dict]] = mapped_column(JSON)
    created_at: Mapped[int] = mapped_column(BigInteger)
    observed_at: Mapped[int] = mapped_column(BigInteger)
    request_hash: Mapped[str]


class Conflict(IdentifiedRow, Base):
    __tablename__ = "conflicts"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id"),
        scoped_fk("event_id", "events"),
        scoped_fk("old_revision_id", "revisions"),
        scoped_fk("incoming_revision_id", "revisions"),
        CheckConstraint("state IN ('OPEN', 'RESOLVED', 'QUARANTINED')"),
    )

    event_id: Mapped[str]
    old_revision_id: Mapped[str]
    incoming_revision_id: Mapped[str]
    state: Mapped[str]
    created_at: Mapped[int] = mapped_column(BigInteger)


class Telemetry(IdentifiedRow, Base):
    __tablename__ = "telemetry"

    operation: Mapped[str]
    model_id: Mapped[str]
    duration_ms: Mapped[int]
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    outcome: Mapped[str]
    created_at: Mapped[int] = mapped_column(BigInteger)
