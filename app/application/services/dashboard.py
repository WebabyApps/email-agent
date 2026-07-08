import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Contact, EmailMessage, Invoice, Meeting, Task
from app.schemas.business import DashboardStats


async def get_dashboard_stats(session: AsyncSession, organization_id: uuid.UUID) -> DashboardStats:
    emails = await _count(session, EmailMessage, organization_id)
    invoices = await _count(session, Invoice, organization_id)
    meetings = await _count(session, Meeting, organization_id)
    tasks = await _count(session, Task, organization_id)
    contacts = await _count(session, Contact, organization_id)
    unread_emails = await session.scalar(
        select(func.count())
        .select_from(EmailMessage)
        .where(EmailMessage.organization_id == organization_id)
        .where(EmailMessage.is_read.is_(False))
    )
    requires_reply = await session.scalar(
        select(func.count())
        .select_from(EmailMessage)
        .where(EmailMessage.organization_id == organization_id)
        .where(EmailMessage.requires_reply.is_(True))
    )
    top_senders_rows = await session.execute(
        select(EmailMessage.sender, func.count().label("count"))
        .where(EmailMessage.organization_id == organization_id)
        .group_by(EmailMessage.sender)
        .order_by(func.count().desc())
        .limit(5)
    )
    category_rows = await session.execute(
        select(EmailMessage.category, func.count().label("count"))
        .where(EmailMessage.organization_id == organization_id)
        .group_by(EmailMessage.category)
        .order_by(func.count().desc())
    )
    return DashboardStats(
        emails=emails,
        invoices=invoices,
        meetings=meetings,
        tasks=tasks,
        contacts=contacts,
        unread_emails=unread_emails or 0,
        requires_reply=requires_reply or 0,
        top_senders=[
            {"sender": sender or "(unknown)", "count": count}
            for sender, count in top_senders_rows.all()
        ],
        category_counts=[
            {"category": category or "Unknown", "count": count}
            for category, count in category_rows.all()
        ],
    )


async def _count(session: AsyncSession, model, organization_id: uuid.UUID) -> int:
    value = await session.scalar(
        select(func.count()).select_from(model).where(model.organization_id == organization_id)
    )
    return int(value or 0)
