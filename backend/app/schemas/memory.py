from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.arbitration import Action
from app.core.claims import Claim, Intent, normalize

Name = Annotated[str, Field(min_length=1, max_length=120)]
DateText = Annotated[str, Field(max_length=40)]
State = Literal["ACTIVE", "HISTORICAL", "DISPUTED", "QUARANTINED"]
EventKey = Literal[
    "verified_migration", "untrusted_conflict", "staging_runtime", "equal_authority_dispute"
]


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Context(StrictInput):
    environment: Name
    scope: Name | None = None


class ClaimInput(StrictInput):
    entity: Name
    predicate: Name
    value: Annotated[str, Field(min_length=1, max_length=240)]
    context: Context
    valid_from: DateText | None = None
    valid_to: DateText | None = None
    evidence_quote: Annotated[str, Field(min_length=1, max_length=1000)]
    intent: Intent = "ASSERT"

    def normalized(self, text: str) -> Claim:
        return normalize(
            **self.model_dump(exclude={"context"}), **self.context.model_dump(), input_text=text
        )


class Ingest(StrictInput):
    claim: ClaimInput
    input_text: Annotated[str, Field(min_length=1, max_length=8000)]
    idempotency_key: Name


class DemoEvent(StrictInput):
    event_key: EventKey
    idempotency_key: Name


class Filters(StrictInput):
    entity: Name | None = None
    predicate: Name | None = None
    context: Context | Name | None = None
    valid_at: DateText | None = None
    known_at: DateText | None = None


class Query(StrictInput):
    filters: Filters = Field(default_factory=Filters)
    question: Annotated[str, Field(max_length=8000)] | None = None
    generate: bool = False


class Resolution(BaseModel):
    action: Action
    event_id: str
    new_revision_ids: list[str]
    old_revision_ids: list[str]
    reason_codes: list[str]
    nli: dict | None = None
    impact_paths: list[dict] = Field(default_factory=list)
    affected: list[str] = Field(default_factory=list)


class EvidenceSummary(BaseModel):
    evidence_id: str
    source_id: str
    source_label: str
    source_kind: str
    authority: int
    simulated: bool
    exact_quote: str
    recorded_at: datetime


class VersionSummary(BaseModel):
    id: str
    fact_id: str
    entity: str
    predicate: str
    context: Context
    value: str
    valid_from: datetime | None
    valid_to: datetime | None
    valid_precision: str
    tx_from: datetime
    tx_to: datetime | None
    state: State
    review_required: bool
    supersedes_revision_id: str | None


class RevisionDTO(VersionSummary):
    evidence: list[EvidenceSummary]


class MemoryList(BaseModel):
    items: list[RevisionDTO]
    total: int
    limit: int
    offset: int


class Audit(Resolution):
    recorded_at: datetime
    observed_at: datetime
    incoming_evidence_id: str


class OriginalEvidence(EvidenceSummary):
    input_text: str
    input_hash: str


class Detail(BaseModel):
    revision: RevisionDTO
    evidence: list[OriginalEvidence]
    history: list[VersionSummary]
    events: list[Audit]


class QueryResult(BaseModel):
    status: Literal["ANSWER", "ABSTAIN", "REVIEW"]
    facts: list[RevisionDTO]
    disputed: list[RevisionDTO]
    cited_revision_ids: list[str]
    answer: str | None
    trace: list[str]
    provider: Literal["deterministic", "ollama", "groq"] = "deterministic"
    proposed_filters: Filters | None = None
    inference: dict | None = None
