from datetime import UTC, datetime
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import insert
from sqlalchemy.engine import Connection

from app.core.clock import to_micros
from app.database.models import Edge, Event, Evidence, Fact, Revision, RevisionEvidence, Source

FIXTURE_ID = "infrastructure-v1"
FIXTURE_START = to_micros(datetime(2026, 11, 1, tzinfo=UTC))

# The tuple order preserves dependent -> prerequisite links.
BASELINE = (
    ("server a", "uses_runtime", "Python 3.10", "Server A uses Python 3.10 in prod."),
    (
        "service b",
        "requires_runtime",
        "Python 3.10",
        "Service B requires Python 3.10 in prod and depends on Server A.",
    ),
    (
        "job c",
        "requires_runtime",
        "Python 3.10",
        "Job C requires Python 3.10 in prod and depends on Service B.",
    ),
)
FIXTURE_NOW = FIXTURE_START + len(BASELINE) - 1


def seed_infrastructure(connection: Connection, workspace_id: str, observed_at: int) -> None:
    source_id = str(uuid4())
    connection.execute(
        insert(Source),
        {
            "id": source_id,
            "workspace_id": workspace_id,
            "kind": "SIMULATED_FIXTURE",
            "authority": 3,
            "label": "Simulated infrastructure records",
            "simulated": True,
            "created_at": FIXTURE_START,
        },
    )
    previous_fact_id = None
    for index, (entity, predicate, value, quote) in enumerate(BASELINE, start=1):
        recorded_at = FIXTURE_START + index - 1
        fact_id, revision_id, evidence_id = (str(uuid4()) for _ in range(3))
        quote_hash = sha256(quote.encode("utf-8")).hexdigest()
        scope = {"workspace_id": workspace_id}
        connection.execute(
            insert(Evidence),
            {
                **scope,
                "id": evidence_id,
                "source_id": source_id,
                "exact_quote": quote,
                "input_hash": quote_hash,
                "input_text": quote,
                "recorded_at": recorded_at,
            },
        )
        connection.execute(
            insert(Fact),
            {
                **scope,
                "id": fact_id,
                "entity_key": entity,
                "predicate": predicate,
                "context_key": "prod",
                "created_at": recorded_at,
            },
        )
        connection.execute(
            insert(Revision),
            {
                **scope,
                "id": revision_id,
                "fact_id": fact_id,
                "value_text": value,
                "value_key": value.casefold(),
                "valid_from": FIXTURE_START,
                "valid_precision": "day",
                "tx_from": recorded_at,
                "state": "ACTIVE",
                "review_required": False,
            },
        )
        connection.execute(
            insert(RevisionEvidence),
            {
                **scope,
                "revision_id": revision_id,
                "evidence_id": evidence_id,
            },
        )
        if previous_fact_id is not None:
            connection.execute(
                insert(Edge),
                {
                    **scope,
                    "id": str(uuid4()),
                    "from_fact_id": fact_id,
                    "to_fact_id": previous_fact_id,
                    "kind": "DEPENDS_ON",
                    "valid_from": FIXTURE_START,
                    "tx_from": recorded_at,
                    "provenance_evidence_id": evidence_id,
                },
            )
        connection.execute(
            insert(Event),
            {
                **scope,
                "id": str(uuid4()),
                "idempotency_key": f"{FIXTURE_ID}:seed:{index}",
                "action": "ACCEPT",
                "reason_codes": ["NEW_SLOT"],
                "incoming_evidence_id": evidence_id,
                "old_revision_ids": [],
                "new_revision_ids": [revision_id],
                "nli": None,
                "impacted": [],
                "created_at": recorded_at,
                "observed_at": observed_at,
                "request_hash": quote_hash,
            },
        )
        previous_fact_id = fact_id
