from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.application.services.mail_accounts import create_mail_account, list_mail_accounts
from app.infrastructure.database.session import get_session
from app.schemas.mail import MailAccountCreate, MailAccountRead


router = APIRouter()


@router.get("", response_model=list[MailAccountRead])
async def list_accounts(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[MailAccountRead]:
    accounts = await list_mail_accounts(session, current.organization.id)
    return [MailAccountRead.model_validate(account) for account in accounts]


@router.post("", response_model=MailAccountRead)
async def create_account(
    payload: MailAccountCreate,
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> MailAccountRead:
    account = await create_mail_account(
        session,
        organization_id=current.organization.id,
        actor_user_id=current.user.id,
        data=payload,
    )
    return MailAccountRead.model_validate(account)
