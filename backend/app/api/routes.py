import logging

from fastapi import APIRouter, Request, Response
from sqlalchemy import inspect, select
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from app.core.errors import ApiError
from app.database.journey import JOURNEY_ID
from app.database.models import Base, Workspace
from app.database.schema import SCHEMA_VERSION
from app.database.sessions import SESSION_COOKIE, open_session
from app.schemas.foundation import ErrorResponse, Health, SessionSummary

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


@router.get("/health", response_model=Health, responses={503: {"model": Health}})
def health(request: Request, response: Response) -> Health:
    settings = request.app.state.settings
    db_ready = False
    try:
        with request.app.state.engine.connect() as connection:
            version = connection.exec_driver_sql("PRAGMA user_version").scalar_one()
            connection.execute(select(Workspace.id).limit(1)).close()
            tables = inspect(connection).get_table_names()
            db_ready = version == SCHEMA_VERSION and Base.metadata.tables.keys() <= set(tables)
    except SQLAlchemyError:
        logger.warning("db_health_failed request_id=%s", request.state.request_id)

    if not db_ready:
        response.status_code = 503
    provider = request.app.state.provider
    providers = provider.details()
    llm = provider.health()
    neural = request.app.state.neural.state
    ready = providers[0]["status"] == neural["embedding"] == neural["nli"] == "ready"
    return Health(
        status=("ready" if ready else "degraded") if db_ready else "unavailable",
        db="ready" if db_ready else "unavailable",
        embedding=neural["embedding"],
        nli=neural["nli"],
        llm=llm,
        mode=settings.llm_provider,
        providers=providers,
        last_successful_provider=provider.last_successful_provider,
    )


def validate_write_origin(request: Request) -> None:
    settings = request.app.state.settings
    if settings.app_env == "production" and request.headers.get("origin") != str(
        settings.app_origin
    ).rstrip("/"):
        raise ApiError(403, "ORIGIN_FORBIDDEN", "The request origin is not allowed.")


@router.post(
    "/session",
    response_model=SessionSummary,
    responses=dict.fromkeys((401, 403, 422, 429, 503), {"model": ErrorResponse}),
)
async def bootstrap_session(request: Request, response: Response) -> SessionSummary:
    return await session_response(request, response)


@router.post("/session/project-journey", response_model=SessionSummary)
async def project_session(request: Request, response: Response) -> SessionSummary:
    return await session_response(request, response, JOURNEY_ID)


@router.post("/session/infrastructure", response_model=SessionSummary)
async def infrastructure_session(request: Request, response: Response) -> SessionSummary:
    return await session_response(request, response, "infrastructure-v1")


async def session_response(request, response, fixture=None):
    settings = request.app.state.settings
    secure = settings.app_env == "production"
    validate_write_origin(request)
    async for chunk in request.stream():
        if chunk:
            raise ApiError(422, "UNEXPECTED_BODY", "The session endpoint requires an empty body.")

    cookie_name = "mm_journey" if fixture == JOURNEY_ID else "mm_infrastructure"
    cookie = request.cookies.get(cookie_name if fixture else SESSION_COOKIE)
    summary, token = await run_in_threadpool(
        open_session, request.app.state.engine, settings, cookie, fixture or "infrastructure-v1"
    )
    cookie_name = "mm_journey" if summary.fixture_id == JOURNEY_ID else "mm_infrastructure"
    for name in (SESSION_COOKIE, cookie_name):
        response.set_cookie(
            name,
            token,
            max_age=settings.session_ttl_days * 86_400,
            httponly=True,
            secure=secure,
            samesite="lax",
        )
    return summary
