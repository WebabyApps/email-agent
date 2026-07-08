from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.application.services.dashboard import get_dashboard_stats
from app.application.services.reports import generate_report, latest_report
from app.domain.enums import ReportPeriod
from app.infrastructure.database.models import Invoice, Meeting, Task
from app.infrastructure.database.session import get_session
from app.schemas.business import DashboardStats, InvoiceRead, MeetingRead, ReportRead, TaskRead


router = APIRouter()


@router.get("/dashboard", response_model=DashboardStats)
async def dashboard(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> DashboardStats:
    return await get_dashboard_stats(session, current.organization.id)


@router.get("/tasks", response_model=list[TaskRead])
async def tasks(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[TaskRead]:
    result = await session.scalars(
        select(Task)
        .where(Task.organization_id == current.organization.id)
        .order_by(Task.created_at.desc())
    )
    return [TaskRead.model_validate(item) for item in result]


@router.get("/invoices", response_model=list[InvoiceRead])
async def invoices(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[InvoiceRead]:
    result = await session.scalars(
        select(Invoice)
        .where(Invoice.organization_id == current.organization.id)
        .order_by(Invoice.created_at.desc())
    )
    return [InvoiceRead.model_validate(item) for item in result]


@router.get("/meetings", response_model=list[MeetingRead])
async def meetings(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[MeetingRead]:
    result = await session.scalars(
        select(Meeting)
        .where(Meeting.organization_id == current.organization.id)
        .order_by(Meeting.created_at.desc())
    )
    return [MeetingRead.model_validate(item) for item in result]


@router.get("/reports/daily", response_model=ReportRead)
async def daily_report(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ReportRead:
    report = await latest_report(
        session,
        organization_id=current.organization.id,
        period=ReportPeriod.DAILY,
    ) or await generate_report(
        session,
        organization_id=current.organization.id,
        period=ReportPeriod.DAILY,
    )
    return ReportRead.model_validate(report)


@router.get("/reports/weekly", response_model=ReportRead)
async def weekly_report(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ReportRead:
    report = await latest_report(
        session,
        organization_id=current.organization.id,
        period=ReportPeriod.WEEKLY,
    ) or await generate_report(
        session,
        organization_id=current.organization.id,
        period=ReportPeriod.WEEKLY,
    )
    return ReportRead.model_validate(report)


@router.get("/reports/monthly", response_model=ReportRead)
async def monthly_report(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ReportRead:
    report = await latest_report(
        session,
        organization_id=current.organization.id,
        period=ReportPeriod.MONTHLY,
    ) or await generate_report(
        session,
        organization_id=current.organization.id,
        period=ReportPeriod.MONTHLY,
    )
    return ReportRead.model_validate(report)


@router.post("/calendar/sync")
async def calendar_sync(current: CurrentUser = Depends(get_current_user)) -> dict[str, str]:
    return {"status": "queued"}
