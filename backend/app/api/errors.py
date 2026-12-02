from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.errors import ApiError
from app.schemas.foundation import ErrorDetail, ErrorResponse


def error_response(request: Request, error: ApiError) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(
            code=error.code,
            message=error.message,
            request_id=request.state.request_id,
            retryable=error.retryable,
        )
    )
    return JSONResponse(status_code=error.status, content=payload.model_dump(mode="json"))
