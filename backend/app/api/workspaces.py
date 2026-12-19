"""Current user and workspaces, and the Demo menu of the First Increment."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import Ctx, get_file_storage, get_session
from app.config import settings
from app.domain.errors import NotFound
from app.schemas.api import ERROR_RESPONSES, DemoResetOut, MeOut, UserOut, WorkspaceOut
from app.seed.demo import reset_demo_data

router = APIRouter(tags=["workspaces"], responses=ERROR_RESPONSES)


@router.get("/me", response_model=MeOut)
def me(ctx: Ctx) -> MeOut:
    user = ctx.user
    return MeOut(
        user=UserOut(id=user.id, name=user.name, email=user.email),
        workspaces=[
            WorkspaceOut(
                id=w.id,
                type=str(w.type),
                name=w.display_name,
                default_project_id=w.get_default_project().id,
            )
            for w in user.get_workspaces()
        ],
        demo_mode=settings.demo_mode,
        account=ctx.account,
    )


@router.post("/demo/reset", response_model=DemoResetOut, tags=["demo"])
def reset_demo(session: Annotated[Session, Depends(get_session)]) -> DemoResetOut:
    """Reloads demo data D0 and D1 (SDD Section 2). Only when DEMO_MODE=true."""
    if not settings.demo_mode:
        raise NotFound("demo")
    reset_demo_data(session, get_file_storage())
    return DemoResetOut()
