import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.domain.enums import ProposedActionStatus
from app.infrastructure.database.models import ProposedAction
from app.infrastructure.database.session import get_session
from app.schemas.business import ProposedActionRead


router = APIRouter()


@router.get("", response_model=list[ProposedActionRead])
async def list_actions(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[ProposedActionRead]:
    result = await session.scalars(
        select(ProposedAction)
        .where(ProposedAction.organization_id == current.organization.id)
        .order_by(ProposedAction.created_at.desc())
        .limit(100)
    )
    return [ProposedActionRead.model_validate(item) for item in result]


@router.post("/{action_id}/approve", response_model=ProposedActionRead)
async def approve_action(
    action_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ProposedActionRead:
    action = await _get_action(session, current.organization.id, action_id)
    action.status = ProposedActionStatus.APPROVED.value
    await session.commit()
    await session.refresh(action)
    return ProposedActionRead.model_validate(action)


@router.post("/{action_id}/reject", response_model=ProposedActionRead)
async def reject_action(
    action_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ProposedActionRead:
    action = await _get_action(session, current.organization.id, action_id)
    action.status = ProposedActionStatus.REJECTED.value
    await session.commit()
    await session.refresh(action)
    return ProposedActionRead.model_validate(action)


async def _get_action(
    session: AsyncSession,
    organization_id: uuid.UUID,
    action_id: uuid.UUID,
) -> ProposedAction:
    action = await session.scalar(
        select(ProposedAction)
        .where(ProposedAction.organization_id == organization_id)
        .where(ProposedAction.id == action_id)
        .limit(1)
    )
    if action is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action not found")
    return action
