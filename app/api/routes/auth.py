from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.application.services.auth import authenticate_user, register_user
from app.core.config import settings
from app.infrastructure.database.session import get_session
from app.schemas.auth import AuthSession, OrganizationRead, UserCreate, UserLogin, UserRead


router = APIRouter()


@router.post("/register", response_model=AuthSession, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserCreate,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> AuthSession:
    try:
        auth_session = await register_user(session, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    response.set_cookie(
        settings.cookie_name,
        auth_session.token.access_token,
        httponly=True,
        samesite="lax",
        secure=settings.app_env == "production",
        max_age=settings.access_token_expire_minutes * 60,
    )
    return AuthSession(
        token=auth_session.token,
        user=UserRead.model_validate(auth_session.user),
        organization=OrganizationRead.model_validate(auth_session.organization),
    )


@router.post("/login", response_model=AuthSession)
async def login(
    payload: UserLogin,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> AuthSession:
    try:
        auth_session = await authenticate_user(session, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    response.set_cookie(
        settings.cookie_name,
        auth_session.token.access_token,
        httponly=True,
        samesite="lax",
        secure=settings.app_env == "production",
        max_age=settings.access_token_expire_minutes * 60,
    )
    return AuthSession(
        token=auth_session.token,
        user=UserRead.model_validate(auth_session.user),
        organization=OrganizationRead.model_validate(auth_session.organization),
    )


@router.get("/me", response_model=UserRead)
async def me(current: CurrentUser = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(current.user)


@router.post("/logout")
async def logout(response: Response) -> dict[str, str]:
    response.delete_cookie(settings.cookie_name)
    return {"status": "logged_out"}
