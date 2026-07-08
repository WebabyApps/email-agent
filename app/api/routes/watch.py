from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.application.services.audit import record_audit_event
from app.infrastructure.database.session import get_session


router = APIRouter()


@router.post("/start")
async def start_watch(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    await record_audit_event(
        session,
        event_type="watch.started",
        organization_id=current.organization.id,
        actor_user_id=current.user.id,
        payload={},
    )
    await session.commit()
    return {"status": "started"}


@router.post("/stop")
async def stop_watch(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    await record_audit_event(
        session,
        event_type="watch.stopped",
        organization_id=current.organization.id,
        actor_user_id=current.user.id,
        payload={},
    )
    await session.commit()
    return {"status": "stopped"}
