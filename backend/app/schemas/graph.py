"""Public graph read models for the explorer and impact inspector."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.memory import Context, EvidenceSummary, Resolution, RevisionDTO, State


class GraphEntity(BaseModel):
    id: str
    type: Literal["entity"]
    label: str


class GraphNode(BaseModel):
    id: str
    type: Literal["memory"]
    label: str
    entity: str
    entity_id: str
    predicate: str
    context: Context
    state: State
    historical_overlay: bool
    revision_id: str
    review_required: bool
    evidence: list[EvidenceSummary]


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    kind: Literal["DEPENDS_ON", "DERIVED_FROM", "SUPPORTS", "CONTRADICTS", "SUPERSEDES"]
    evidence_id: str | None


class GraphDTO(BaseModel):
    nodes: list[GraphNode]
    entities: list[GraphEntity]
    edges: list[GraphEdge]
    truncated: bool
    clock_mode: str
    logical_now: datetime


class ImpactItem(BaseModel):
    fact_id: str
    depth: int
    path: list[str]
    reason_code: str


class ImpactDTO(BaseModel):
    root_id: str
    items: list[ImpactItem]
    total: int
    truncated: bool


class ConflictItem(BaseModel):
    id: str
    state: str
    old: RevisionDTO
    incoming: RevisionDTO
    event: Resolution


class ConflictList(BaseModel):
    items: list[ConflictItem]
    limit: int
    offset: int
