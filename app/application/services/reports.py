import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import ReportPeriod
from app.infrastructure.database.models import EmailMessage, Invoice, Meeting, Report, Task
from app.infrastructure.llm import build_llm_client


async def generate_report(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    period: ReportPeriod,
) -> Report:
    start = _period_start(period)
    emails = await _recent(session, EmailMessage, organization_id, start)
    invoices = await _recent(session, Invoice, organization_id, start)
    meetings = await _recent(session, Meeting, organization_id, start)
    tasks = await _recent(session, Task, organization_id, start)
    sections = {
        "new_invoices": len(invoices),
        "new_meetings": len(meetings),
        "new_tasks": len(tasks),
        "important_emails": [
            {"subject": email.subject, "sender": email.sender}
            for email in emails
            if email.category in {"Important", "Support"}
        ],
        "emails_requiring_reply": [
            {"subject": email.subject, "sender": email.sender}
            for email in emails
            if email.requires_reply
        ],
    }
    title = f"{period.value.title()} report"
    summary = await build_llm_client().summarize_report(title, sections)
    report = Report(
        organization_id=organization_id,
        period=period.value,
        title=title,
        content={"summary": summary, "sections": sections},
    )
    session.add(report)
    await session.commit()
    await session.refresh(report)
    return report


async def latest_report(
    session: AsyncSession,
    *,
    organization_id: uuid.UUID,
    period: ReportPeriod,
) -> Report | None:
    return await session.scalar(
        select(Report)
        .where(Report.organization_id == organization_id)
        .where(Report.period == period.value)
        .order_by(Report.created_at.desc())
        .limit(1)
    )


async def _recent(session: AsyncSession, model, organization_id: uuid.UUID, start: datetime) -> list:
    result = await session.scalars(
        select(model)
        .where(model.organization_id == organization_id)
        .where(model.created_at >= start)
        .order_by(model.created_at.desc())
    )
    return list(result)


def _period_start(period: ReportPeriod) -> datetime:
    now = datetime.now(UTC)
    if period == ReportPeriod.WEEKLY:
        return now - timedelta(days=7)
    if period == ReportPeriod.MONTHLY:
        return now - timedelta(days=30)
    return now - timedelta(days=1)
