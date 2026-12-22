"""One error shape everywhere (docs/api-contract.md) and SRS-NFR-ERR-01 for internal errors."""

import logging
import secrets

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.errors import NotFound, Refused, ValidationFailed

log = logging.getLogger("jester.errors")
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_reference_id() -> str:
    return "ERR-" + "".join(secrets.choice(_ALPHABET) for _ in range(5))


def _field_name(loc: tuple) -> str:
    parts = [str(p) for p in loc if p not in ("body", "query", "path", "header")]
    for p in parts:  # the first named part: "checkpoints" for ("body", "checkpoints", 2)
        if not p.isdigit():
            return p
    return "body"


def install(app: FastAPI) -> None:
    @app.exception_handler(ValidationFailed)
    async def validation_failed(_: Request, exc: ValidationFailed) -> JSONResponse:
        return JSONResponse({"error": "validation", "invalidFields": exc.fields}, status_code=422)

    @app.exception_handler(RequestValidationError)
    async def request_invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        # An id in the path that is not a UUID cannot exist: the same 404 as an unknown id
        # (SRS-NFR-SEC-03).
        if any(tuple(e.get("loc", ()))[:1] == ("path",) for e in exc.errors()):
            return JSONResponse({"error": "not_found"}, status_code=404)
        fields = list(dict.fromkeys(_field_name(tuple(e.get("loc", ()))) for e in exc.errors()))
        return JSONResponse({"error": "validation", "invalidFields": fields}, status_code=422)

    @app.exception_handler(Refused)
    async def refused(_: Request, exc: Refused) -> JSONResponse:
        body: dict = {"error": "refused", "code": exc.code}
        if exc.max_allowed is not None:
            body["maxAllowed"] = exc.max_allowed
        return JSONResponse(body, status_code=422)

    @app.exception_handler(NotFound)
    async def not_found(_: Request, __: NotFound) -> JSONResponse:
        return JSONResponse({"error": "not_found"}, status_code=404)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return JSONResponse({"error": "not_found"}, status_code=404)
        return JSONResponse(
            {"error": "http", "status": exc.status_code}, status_code=exc.status_code
        )

    @app.exception_handler(IntegrityError)
    async def integrity(request: Request, exc: IntegrityError) -> JSONResponse:
        text = str(exc.orig)
        if "at most 10 personas" in text:
            return JSONResponse(
                {"error": "refused", "code": "persona_limit", "maxAllowed": 10}, status_code=422
            )
        if "at most 5 fixture files" in text:
            return JSONResponse(
                {"error": "refused", "code": "fixture_limit", "maxAllowed": 5}, status_code=422
            )
        return await internal(request, exc)

    @app.exception_handler(Exception)
    async def internal(request: Request, exc: Exception) -> JSONResponse:
        # SRS-NFR-ERR-01: a plain message with a reference number; details only in the log.
        reference = new_reference_id()
        log.error(
            "internal error %s on %s %s", reference, request.method, request.url.path, exc_info=exc
        )
        return JSONResponse({"error": "internal", "referenceId": reference}, status_code=500)
