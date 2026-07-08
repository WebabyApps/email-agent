import re
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.audit import record_audit_event
from app.core.security import create_access_token, hash_password, verify_password
from app.domain.enums import UserRole
from app.infrastructure.database.models import Organization, User, now_utc
from app.schemas.auth import Token, UserCreate, UserLogin


@dataclass(frozen=True)
class AuthenticatedUser:
    user: User
    organization: Organization
    token: Token


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or f"tenant-{uuid.uuid4().hex[:8]}"


async def unique_organization_slug(session: AsyncSession, name: str) -> str:
    base = slugify(name)
    slug = base
    suffix = 2
    while True:
        existing = await session.scalar(select(Organization.id).where(Organization.slug == slug))
        if existing is None:
            return slug
        slug = f"{base}-{suffix}"
        suffix += 1


async def register_user(session: AsyncSession, data: UserCreate) -> AuthenticatedUser:
    existing_user = await session.scalar(select(User).where(User.email == data.email.lower()))
    if existing_user is not None:
        raise ValueError("User with this email already exists")

    org_name = data.organization_name or f"{data.full_name}'s workspace"
    organization = Organization(name=org_name, slug=await unique_organization_slug(session, org_name))
    session.add(organization)
    await session.flush()

    user = User(
        organization_id=organization.id,
        email=data.email.lower(),
        full_name=data.full_name,
        hashed_password=hash_password(data.password),
        role=UserRole.OWNER.value,
    )
    session.add(user)
    await session.flush()
    await record_audit_event(
        session,
        event_type="user.registered",
        organization_id=organization.id,
        actor_user_id=user.id,
        payload={"email": user.email},
    )
    await session.commit()
    await session.refresh(user)
    await session.refresh(organization)
    token = Token(
        access_token=create_access_token(
            subject=user.id,
            organization_id=organization.id,
            role=user.role,
        )
    )
    return AuthenticatedUser(user=user, organization=organization, token=token)


async def authenticate_user(session: AsyncSession, data: UserLogin) -> AuthenticatedUser:
    user = await session.scalar(select(User).where(User.email == data.email.lower()))
    if user is None or not user.is_active or not verify_password(data.password, user.hashed_password):
        raise ValueError("Invalid email or password")
    organization = await session.get(Organization, user.organization_id)
    if organization is None:
        raise ValueError("User organization does not exist")
    user.last_login_at = now_utc()
    await record_audit_event(
        session,
        event_type="user.logged_in",
        organization_id=organization.id,
        actor_user_id=user.id,
        payload={"email": user.email},
    )
    await session.commit()
    token = Token(
        access_token=create_access_token(
            subject=user.id,
            organization_id=organization.id,
            role=user.role,
        )
    )
    return AuthenticatedUser(user=user, organization=organization, token=token)
