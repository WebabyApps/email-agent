import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.audit import record_audit_event
from app.core.security import secret_cipher
from app.infrastructure.database.models import MailAccount
from app.schemas.mail import MailAccountCreate


async def create_mail_account(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    data: MailAccountCreate,
) -> MailAccount:
    encrypted_credentials = {
        key: secret_cipher.encrypt(value)
        for key, value in data.credentials.items()
        if isinstance(value, str) and value
    }
    account = MailAccount(
        organization_id=organization_id,
        provider=data.provider.value,
        email_address=str(data.email_address).lower(),
        encrypted_credentials=encrypted_credentials,
        poll_interval=data.poll_interval,
        timezone=data.timezone,
        language=data.language,
        enabled=data.enabled,
    )
    session.add(account)
    await session.flush()
    await record_audit_event(
        session,
        event_type="mail_account.created",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        payload={"provider": account.provider, "email_address": account.email_address},
    )
    await session.commit()
    await session.refresh(account)
    return account


async def list_mail_accounts(session: AsyncSession, organization_id: uuid.UUID) -> list[MailAccount]:
    result = await session.scalars(
        select(MailAccount)
        .where(MailAccount.organization_id == organization_id)
        .order_by(MailAccount.created_at.desc())
    )
    return list(result)
