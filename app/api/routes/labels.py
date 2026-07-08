from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.application.services.emails import apply_labels
from app.infrastructure.database.session import get_session
from app.schemas.mail import ApplyLabelsRequest, EmailRead


router = APIRouter()


@router.post("/apply", response_model=EmailRead)
async def apply(
    payload: ApplyLabelsRequest,
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> EmailRead:
    try:
        email = await apply_labels(
            session,
            organization_id=current.organization.id,
            actor_user_id=current.user.id,
            email_id=payload.email_id,
            labels=payload.labels,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return EmailRead.model_validate(email)
