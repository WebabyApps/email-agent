import uuid

from fastapi import APIRouter, Depends, Form, Request, Response, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.application.services.auth import authenticate_user, register_user
from app.application.services.dashboard import get_dashboard_stats
from app.application.services.emails import create_email, list_emails
from app.core.config import settings
from app.core.security import decode_access_token
from app.infrastructure.database.models import Organization, ProposedAction, User
from app.infrastructure.database.session import get_session
from app.schemas.auth import UserCreate, UserLogin
from app.schemas.mail import EmailCreate


router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory="app/web/templates")


@router.get("/")
async def home(request: Request, session: AsyncSession = Depends(get_session)):
    current = await current_user_from_cookie(request, session)
    if current is None:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)
    return RedirectResponse("/workspace", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@router.post("/login")
async def login_submit(
    response: Response,
    request: Request,
    email: str = Form(),
    password: str = Form(),
    session: AsyncSession = Depends(get_session),
):
    try:
        auth_session = await authenticate_user(session, UserLogin(email=email, password=password))
    except ValueError:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid email or password"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    redirect = RedirectResponse("/workspace", status_code=status.HTTP_303_SEE_OTHER)
    set_auth_cookie(redirect, auth_session.token.access_token)
    return redirect


@router.get("/register")
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request, "error": None})


@router.post("/register")
async def register_submit(
    request: Request,
    email: str = Form(),
    full_name: str = Form(),
    organization_name: str = Form(default=""),
    password: str = Form(),
    session: AsyncSession = Depends(get_session),
):
    try:
        auth_session = await register_user(
            session,
            UserCreate(
                email=email,
                full_name=full_name,
                organization_name=organization_name or None,
                password=password,
            ),
        )
    except ValueError as exc:
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "error": str(exc)},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    redirect = RedirectResponse("/workspace", status_code=status.HTTP_303_SEE_OTHER)
    set_auth_cookie(redirect, auth_session.token.access_token)
    return redirect


@router.post("/logout")
async def logout():
    redirect = RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)
    redirect.delete_cookie(settings.cookie_name)
    return redirect


@router.get("/workspace")
async def workspace(request: Request, session: AsyncSession = Depends(get_session)):
    current = await current_user_from_cookie(request, session)
    if current is None:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)
    stats = await get_dashboard_stats(session, current.organization.id)
    emails = await list_emails(session, organization_id=current.organization.id, limit=20)
    actions_result = await session.scalars(
        select(ProposedAction)
        .where(ProposedAction.organization_id == current.organization.id)
        .order_by(ProposedAction.created_at.desc())
        .limit(20)
    )
    return templates.TemplateResponse(
        "workspace.html",
        {
            "request": request,
            "current": current,
            "stats": stats,
            "emails": emails,
            "actions": list(actions_result),
        },
    )


@router.post("/workspace/demo-email")
async def demo_email(request: Request, session: AsyncSession = Depends(get_session)):
    current = await current_user_from_cookie(request, session)
    if current is None:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)
    await create_email(
        session,
        organization_id=current.organization.id,
        actor_user_id=current.user.id,
        data=EmailCreate(
            subject="Faktura FV/2026/07/001 - termin platnosci 2026-07-20",
            sender="Anna Kowalska <anna@example.com>",
            recipients=[current.user.email],
            body_text=(
                "Dzien dobry, w zalaczeniu faktura nr FV/2026/07/001. "
                "Kontrahent: Example Sp. z o.o. NIP 123-456-78-90. "
                "Netto 1000,00 VAT 230,00 brutto 1230,00 PLN. "
                "Termin platnosci 2026-07-20. Rachunek PL 12 1234 1234 1234 1234 1234 1234."
            ),
        ),
    )
    return RedirectResponse("/workspace", status_code=status.HTTP_303_SEE_OTHER)


async def current_user_from_cookie(
    request: Request,
    session: AsyncSession,
) -> CurrentUser | None:
    token = request.cookies.get(settings.cookie_name)
    if not token:
        return None
    try:
        payload = decode_access_token(token)
    except ValueError:
        return None
    user = await session.get(User, uuid.UUID(str(payload["sub"])))
    organization = await session.get(Organization, uuid.UUID(str(payload["org"])))
    if user is None or organization is None or not user.is_active:
        return None
    return CurrentUser(user=user, organization=organization)


def set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        settings.cookie_name,
        token,
        httponly=True,
        samesite="lax",
        secure=settings.app_env == "production",
        max_age=settings.access_token_expire_minutes * 60,
    )
