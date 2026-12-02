from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

ProviderKind = Literal["ollama", "groq", "disabled"]
ProviderStatus = Literal["not_initialized", "ready", "unavailable", "disabled", "unconfigured"]


class ProviderHealth(BaseModel):
    provider: ProviderKind
    model: str | None
    status: ProviderStatus


class Health(BaseModel):
    status: Literal["ready", "degraded", "unavailable"]
    db: Literal["ready", "unavailable"]
    embedding: Literal["not_initialized", "ready", "unavailable"]
    nli: Literal["not_initialized", "ready", "unavailable"]
    llm: ProviderStatus
    mode: ProviderKind
    providers: list[ProviderHealth]
    last_successful_provider: Literal["ollama", "groq"] | None


class SessionSummary(BaseModel):
    workspace_id: UUID
    fixture_id: str | None
    expires_at: datetime
    clock_mode: Literal["REAL", "SIMULATED"]
    logical_now: datetime


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str
    retryable: bool


class ErrorResponse(BaseModel):
    error: ErrorDetail
