from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from app.services.target_url_checker import TargetUrlChecker
from app.services.test_start import TargetUrlLookup, TestNotFoundError, default_checker, start_test

router = APIRouter(prefix="/api/v1/tests", tags=["tests"])


class StartTestResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    result: Literal["passed", "warning", "refused"]
    http_status: int | None = None
    reason: (
        Literal[
            "invalid_url", "private_host", "dns", "connection", "tls", "timeout", "server_error"
        ]
        | None
    ) = None


async def get_target_url_lookup() -> TargetUrlLookup:
    # TODO(F2a): replace with the test repository (TestService) once the Test model is merged.
    async def lookup(test_id: str) -> str | None:
        return None

    return lookup


def get_checker() -> TargetUrlChecker:
    return default_checker()


@router.post("/{test_id}/start", response_model=StartTestResponse, response_model_by_alias=True)
async def start(
    test_id: str,
    lookup: Annotated[TargetUrlLookup, Depends(get_target_url_lookup)],
    checker: Annotated[TargetUrlChecker, Depends(get_checker)],
) -> StartTestResponse:
    try:
        result = await start_test(test_id, lookup, checker)
    except TestNotFoundError:
        raise HTTPException(status_code=404, detail="Test not found") from None
    return StartTestResponse(
        result=result.status.value,
        http_status=result.http_status,
        reason=result.reason.value if result.reason else None,
    )
