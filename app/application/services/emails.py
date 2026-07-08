import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.audit import record_audit_event
from app.application.services.pipeline import process_email
from app.infrastructure.database.models import Attachment, EmailMessage
from app.infrastructure.mail.attachments import extract_attachment_text
from app.infrastructure.mail.parser import ParsedEmail
from app.infrastructure.vector import VectorStore
from app.schemas.mail import EmailCreate


async def list_emails(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
) -> list[EmailMessage]:
    result = await session.scalars(
        select(EmailMessage)
        .where(EmailMessage.organization_id == organization_id)
        .order_by(desc(EmailMessage.received_at), desc(EmailMessage.created_at))
        .limit(limit)
        .offset(offset)
    )
    return list(result)


async def get_email(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    email_id: uuid.UUID,
) -> EmailMessage | None:
    return await session.scalar(
        select(EmailMessage)
        .where(EmailMessage.organization_id == organization_id)
        .where(EmailMessage.id == email_id)
        .limit(1)
    )


async def create_email(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    data: EmailCreate,
    run_agents: bool = True,
) -> EmailMessage:
    email = EmailMessage(
        organization_id=organization_id,
        mail_account_id=data.mail_account_id,
        provider_message_id=data.provider_message_id,
        uid=data.uid,
        thread_id=data.thread_id,
        subject=data.subject,
        sender=data.sender,
        recipients=data.recipients,
        cc=data.cc,
        received_at=data.received_at,
        body_text=data.body_text,
        body_html=data.body_html,
        headers=data.headers,
    )
    session.add(email)
    await session.flush()
    await record_audit_event(
        session,
        event_type="email.created",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        payload={"email_id": str(email.id), "subject": email.subject},
    )
    if run_agents:
        await process_email(session, email.id)
    else:
        await session.commit()
    await session.refresh(email)
    return email


async def ingest_parsed_email(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    mail_account_id: uuid.UUID | None,
    parsed: ParsedEmail,
) -> EmailMessage:
    email = EmailMessage(
        organization_id=organization_id,
        mail_account_id=mail_account_id,
        provider_message_id=parsed.provider_message_id,
        uid=parsed.uid,
        thread_id=parsed.thread_id,
        subject=parsed.subject,
        sender=parsed.sender,
        recipients=parsed.recipients,
        cc=parsed.cc,
        received_at=parsed.received_at,
        body_text=parsed.body_text,
        body_html=parsed.body_html,
        headers=parsed.headers,
    )
    session.add(email)
    await session.flush()
    for attachment in parsed.attachments:
        extracted_text = await extract_attachment_text(
            attachment.filename,
            attachment.content_type,
            attachment.content,
        )
        session.add(
            Attachment(
                organization_id=organization_id,
                email_id=email.id,
                filename=attachment.filename,
                content_type=attachment.content_type,
                extracted_text=extracted_text,
                size_bytes=len(attachment.content),
            )
        )
    await process_email(session, email.id)
    await session.refresh(email)
    return email


async def reprocess_email(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    email_id: uuid.UUID,
) -> dict[str, object]:
    email = await get_email(session, organization_id=organization_id, email_id=email_id)
    if email is None:
        raise ValueError("Email not found")
    return await process_email(session, email.id)


async def apply_labels(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    email_id: uuid.UUID,
    labels: list[str],
) -> EmailMessage:
    email = await get_email(session, organization_id=organization_id, email_id=email_id)
    if email is None:
        raise ValueError("Email not found")
    existing = set(email.labels)
    email.labels = sorted(existing.union(labels))
    await record_audit_event(
        session,
        event_type="email.labels_applied",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        payload={"email_id": str(email.id), "labels": labels},
    )
    await session.commit()
    await session.refresh(email)
    return email


async def search_emails(
    *,
    organization_id: uuid.UUID,
    query: str,
    limit: int = 10,
) -> list[dict[str, object]]:
    return await VectorStore().search_emails(organization_id=organization_id, query=query, limit=limit)
