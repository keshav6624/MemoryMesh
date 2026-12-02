import json
from collections.abc import Callable, Coroutine
from contextlib import AbstractContextManager
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Request, Response
from fastapi import Query as QueryParams
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from starlette.types import Message

from app.api.routes import validate_write_origin
from app.core.config import ROOT
from app.core.errors import ApiError
from app.database.journey import catalog
from app.database.models import Workspace
from app.database.sessions import SESSION_COOKIE, TOKEN_FORMAT
from app.graph import views
from app.intelligence import service
from app.intelligence.tasks import Extract, extract
from app.memory import retrieval
from app.memory.demo import EVENTS
from app.memory.ingestion import apply_fixture, ingest
from app.memory.transaction import workspace_transaction
from app.schemas.foundation import ErrorResponse
from app.schemas.graph import ConflictList, GraphDTO, ImpactDTO
from app.schemas.memory import (
    DateText,
    DemoEvent,
    Detail,
    Filters,
    Ingest,
    MemoryList,
    Name,
    Query,
    QueryResult,
    Resolution,
    State,
)


class MemoryRoute(APIRoute):
    """Bound the streamed body before FastAPI parses JSON, including chunked requests."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handle = super().get_route_handler()

        async def bounded(request: Request) -> Response:
            if not TOKEN_FORMAT.fullmatch(request.cookies.get(SESSION_COOKIE, "")):
                raise ApiError(401, "SESSION_INVALID", "A valid workspace session is required.")
            if request.method != "POST":
                return await handle(request)
            if request.query_params:
                raise ApiError(422, "INVALID_REQUEST", "This endpoint accepts body fields only.")
            validate_write_origin(request)
            data = bytearray()
            async for part in request.stream():
                if len(data) + len(part) > 16384:
                    raise ApiError(413, "BODY_TOO_LARGE", "Request body exceeds 16 KiB.")
                data.extend(part)

            consumed = False

            async def receive() -> Message:
                nonlocal consumed
                if consumed:
                    return await request.receive()
                consumed = True
                return {"type": "http.request", "body": bytes(data), "more_body": False}

            return await handle(Request(request.scope, receive))

        return bounded


router = APIRouter(
    prefix="/api",
    route_class=MemoryRoute,
    responses=dict.fromkeys((401, 403, 404, 409, 413, 422, 429, 503), {"model": ErrorResponse}),
)


def transaction(
    request: Request, *, write: bool = False
) -> AbstractContextManager[tuple[Session, Workspace]]:
    return workspace_transaction(
        request.app.state.engine, request.cookies.get(SESSION_COOKIE), write=write
    )


@router.post("/memories/ingest")
def structured_ingest(body: Ingest, request: Request) -> Resolution:
    assessment = service.prepare(body, request, transaction)
    with transaction(request, write=True) as (db, ws):
        return ingest(
            db,
            ws,
            body,
            fact_limit=request.app.state.settings.max_workspace_facts,
            assessment=assessment,
        )


@router.post("/demo/event")
def demo_event(body: DemoEvent, request: Request) -> Resolution:
    fixture = EVENTS[body.event_key]
    data = Ingest(
        claim=fixture.proposal(), input_text=fixture.quote, idempotency_key=body.idempotency_key
    )
    assessment = service.prepare(data, request, transaction)
    with transaction(request, write=True) as (db, ws):
        return apply_fixture(
            db,
            ws,
            fixture,
            body.event_key,
            body.idempotency_key,
            request.app.state.settings.max_workspace_facts,
            assessment,
        )


class ListParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    entity: Name | None = None
    predicate: Name | None = None
    context: Name | None = None
    valid_at: DateText | None = None
    known_at: DateText | None = None
    state: State | None = None
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=2147483647)


@router.get("/memories")
def memories(request: Request, params: Annotated[ListParams, QueryParams()]) -> MemoryList:
    filters = Filters(**params.model_dump(exclude={"state", "limit", "offset"}))
    with transaction(request) as (db, ws):
        return retrieval.list_memories(db, ws, filters, params.state, params.limit, params.offset)


@router.get("/memories/{id}")
def memory_detail(id: UUID, request: Request) -> Detail:
    with transaction(request) as (db, ws):
        return retrieval.detail(db, ws, str(id))


@router.post("/memories/extract")
async def extract_proposals(body: Extract, request: Request):
    opts, clock = service.options(request, transaction)
    return await extract(request.app.state.provider, body.text, opts, clock)


@router.post("/query")
async def structured_query(body: Query, request: Request) -> QueryResult:
    return await service.query(body, request, transaction)


class TimeParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    valid_at: DateText | None = None
    known_at: DateText | None = None


class GraphParams(TimeParams):
    entity: Name | None = None
    include_history: bool = False
    limit: int = Field(default=200, ge=1, le=200)


@router.get("/graph", response_model=GraphDTO)
def graph_view(request: Request, params: Annotated[GraphParams, QueryParams()]):
    with transaction(request) as (db, ws):
        return views.graph(
            db,
            ws,
            Filters(**params.model_dump(exclude={"include_history", "limit"})),
            params.include_history,
            min(params.limit, request.app.state.settings.max_graph_nodes),
        )


@router.get("/impact/{fact_id}", response_model=ImpactDTO)
def impact_view(fact_id: UUID, request: Request, params: Annotated[TimeParams, QueryParams()]):
    with transaction(request) as (db, ws):
        return views.impact(
            db,
            ws,
            str(fact_id),
            Filters(**params.model_dump()),
            request.app.state.settings.max_graph_nodes,
        )


class ConflictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    state: Literal["OPEN", "RESOLVED", "QUARANTINED"] | None = None
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=2147483647)


@router.get("/conflicts", response_model=ConflictList)
def conflict_view(request: Request, params: Annotated[ConflictParams, QueryParams()]):
    with transaction(request) as (db, ws):
        return views.conflicts(db, ws, params.state, params.limit, params.offset)


EVALUATION_REPORT = ROOT / "artifacts" / "reports" / "benchmark.json"


@router.get("/project-journey")
def project_catalog(request: Request):
    with transaction(request):
        return catalog()


@router.get("/evaluation/project-comparison")
def project_comparison(request: Request):
    with transaction(request):
        path = ROOT / "artifacts" / "reports" / "project-comparison.json"
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"status": "not_run"}
        except (OSError, ValueError) as exc:
            raise ApiError(503, "EVALUATION_UNAVAILABLE", "Project report is unreadable.") from exc
        if not isinstance(report, dict) or not isinstance(report.get("providers"), dict):
            raise ApiError(503, "EVALUATION_UNAVAILABLE", "Project report is invalid.")
        return {"status": "available", "report": report}


@router.get("/evaluation")
def evaluation_status(request: Request) -> dict[str, Any]:
    with transaction(request):
        try:
            report = json.loads(EVALUATION_REPORT.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"status": "not_run"}
        except (OSError, ValueError) as exc:
            raise ApiError(
                503, "EVALUATION_UNAVAILABLE", "The evaluation report is unreadable."
            ) from exc
        if (
            not isinstance(report, dict)
            or report.get("split") != "test"
            or not {"run_id", "created_at", "git_sha", "systems", "by_category", "failures"}
            <= report.keys()
        ):
            raise ApiError(
                503, "EVALUATION_UNAVAILABLE", "The held-out evaluation report is invalid."
            )
        return {"status": "complete", "report": report}
