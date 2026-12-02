import logging
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from app.api.errors import error_response
from app.api.memory import router as memory_router
from app.api.routes import router
from app.core.config import Settings
from app.core.errors import ApiError
from app.database.schema import initialize_schema, make_engine
from app.database.sessions import SESSION_COOKIE
from app.intelligence.neural import Neural
from app.intelligence.provider import Provider

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        path = settings.database_file
        path.parent.mkdir(parents=True, exist_ok=True)
        engine = make_engine(path)
        try:
            initialize_schema(engine)
            app.state.engine = engine
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="MemoryMesh", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.neural = Neural(settings)
    app.state.provider = Provider(settings)

    @app.middleware("http")
    async def request_metadata(request: Request, call_next):
        request.state.request_id = uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        response = error_response(request, exc)
        if exc.code == "SESSION_INVALID":
            response.delete_cookie(
                SESSION_COOKIE,
                httponly=True,
                secure=settings.app_env == "production",
                samesite="lax",
            )
        return response

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, _exc: SQLAlchemyError) -> JSONResponse:
        logger.warning("db_request_failed request_id=%s", request.state.request_id)
        return error_response(
            request, ApiError(503, "DB_UNAVAILABLE", "Database unavailable.", retryable=True)
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
        response = error_response(request, ApiError(exc.status_code, "HTTP_ERROR", str(exc.detail)))
        if exc.headers:
            response.headers.update(exc.headers)
        return response

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Report field names only. Inputs and exception contexts may contain private text.
        first = exc.errors()[0]
        field = ".".join(str(part) for part in first["loc"])
        return error_response(
            request, ApiError(422, "INVALID_REQUEST", f"Invalid request field: {field}")
        )

    app.include_router(router)
    app.include_router(memory_router)
    return app


app = create_app()
