import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.application.services.emails import (
    create_email,
    get_email,
    list_emails,
    reprocess_email,
    search_emails,
)
from app.infrastructure.database.session import get_session
from app.schemas.mail import EmailCreate, EmailDetail, EmailRead, EmailSearchResult, ReprocessRequest


router = APIRouter()


@router.get("", response_model=list[EmailRead])
async def index(
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[EmailRead]:
    emails = await list_emails(
        session,
        organization_id=current.organization.id,
        limit=limit,
        offset=offset,
    )
    return [EmailRead.model_validate(email) for email in emails]


@router.post("", response_model=EmailRead, status_code=status.HTTP_201_CREATED)
async def create(
    payload: EmailCreate,
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> EmailRead:
    email = await create_email(
        session,
        organization_id=current.organization.id,
        actor_user_id=current.user.id,
        data=payload,
    )
    return EmailRead.model_validate(email)


@router.get("/search", response_model=list[EmailSearchResult])
async def search(
    q: str = Query(min_length=2),
    current: CurrentUser = Depends(get_current_user),
) -> list[EmailSearchResult]:
    results = await search_emails(organization_id=current.organization.id, query=q)
    return [
        EmailSearchResult(
            email_id=uuid.UUID(str(item["email_id"])),
            subject=str(item["subject"]),
            sender=str(item["sender"]),
            score=float(item["score"]),
            snippet=str(item["snippet"]),
        )
        for item in results
        if item.get("email_id")
    ]


@router.get("/{email_id}", response_model=EmailDetail)
async def show(
    email_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> EmailDetail:
    email = await get_email(session, organization_id=current.organization.id, email_id=email_id)
    if email is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found")
    return EmailDetail.model_validate(email)


@router.post("/reprocess")
async def reprocess(
    payload: ReprocessRequest,
    current: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, object]:
    if payload.email_id is None:
        latest = await list_emails(session, organization_id=current.organization.id, limit=1)
        if not latest:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No emails to reprocess")
        email_id = latest[0].id
    else:
        email_id = payload.email_id
    try:
        return await reprocess_email(
            session,
            organization_id=current.organization.id,
            email_id=email_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
