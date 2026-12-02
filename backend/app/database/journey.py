"""Fixed, source-grounded project snapshot; no user-selected trust or source paths."""

import json
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from sqlalchemy import insert

from app.database.models import Edge, Event, Evidence, Fact, Revision, RevisionEvidence, Source

JOURNEY_ID = "project-journey-v1"
DATA = Path(__file__).with_name("project_journey.json")


def catalog():
    return json.loads(DATA.read_text(encoding="utf-8"))


def seed_journey(connection, workspace_id, observed_at):
    """Only called inside the serialized new-workspace transaction.

    Dates are deliberately unknown on the valid axis; recording time is actual load time.
    Tier 3 denotes the controlled replay fixture, not real-world infallibility.
    """
    data = catalog()
    scope = {"workspace_id": workspace_id}
    identities = {}
    for item in data["claims"]:
        source_id, evidence_id, fact_id, revision_id = (str(uuid4()) for _ in range(4))
        text = item["quote"]
        digest = sha256(text.encode()).hexdigest()
        connection.execute(
            insert(Source),
            dict(
                **scope,
                id=source_id,
                kind="SIMULATED_FIXTURE",
                authority=3,
                label="Project snapshot fixture · " + item["source"],
                simulated=True,
                created_at=observed_at,
            ),
        )
        connection.execute(
            insert(Evidence),
            dict(
                **scope,
                id=evidence_id,
                source_id=source_id,
                exact_quote=text,
                input_text=text,
                input_hash=digest,
                recorded_at=observed_at,
            ),
        )
        connection.execute(
            insert(Fact),
            dict(
                **scope,
                id=fact_id,
                entity_key=item["entity"].casefold(),
                predicate=item["predicate"],
                context_key="global",
                created_at=observed_at,
            ),
        )
        connection.execute(
            insert(Revision),
            dict(
                **scope,
                id=revision_id,
                fact_id=fact_id,
                value_text=item["value"],
                value_key=item["value"].casefold(),
                valid_from=None,
                valid_precision="unknown",
                tx_from=observed_at,
                state="ACTIVE",
                review_required=False,
            ),
        )
        connection.execute(
            insert(RevisionEvidence),
            dict(
                **scope,
                revision_id=revision_id,
                evidence_id=evidence_id,
            ),
        )
        connection.execute(
            insert(Event),
            dict(
                **scope,
                id=str(uuid4()),
                idempotency_key=f"{JOURNEY_ID}:{item['id']}",
                action="ACCEPT",
                reason_codes=["NEW_SLOT", "CURATED_SNAPSHOT"],
                incoming_evidence_id=evidence_id,
                old_revision_ids=[],
                new_revision_ids=[revision_id],
                nli=None,
                impacted=[],
                created_at=observed_at,
                observed_at=observed_at,
                request_hash=digest,
            ),
        )
        identities[item["id"]] = fact_id, evidence_id
    for edge in data["dependencies"]:
        fact_id, evidence_id = identities[edge["dependent"]]
        # Evidence for each dependency is independently preserved, not inferred from a name.
        source_id, edge_evidence = str(uuid4()), str(uuid4())
        connection.execute(
            insert(Source),
            dict(
                **scope,
                id=source_id,
                kind="SIMULATED_FIXTURE",
                authority=3,
                label="Project dependency fixture · " + edge["source"],
                simulated=True,
                created_at=observed_at,
            ),
        )
        connection.execute(
            insert(Evidence),
            dict(
                **scope,
                id=edge_evidence,
                source_id=source_id,
                exact_quote=edge["quote"],
                input_text=edge["quote"],
                input_hash=sha256(edge["quote"].encode()).hexdigest(),
                recorded_at=observed_at,
            ),
        )
        connection.execute(
            insert(Edge),
            dict(
                **scope,
                id=str(uuid4()),
                from_fact_id=fact_id,
                to_fact_id=identities[edge["prerequisite"]][0],
                kind="DEPENDS_ON",
                valid_from=None,
                tx_from=observed_at,
                provenance_evidence_id=edge_evidence,
            ),
        )
