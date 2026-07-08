import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import AuditLog


async def record_audit_event(
    session: AsyncSession,
    *,
    event_type: str,
    organization_id: uuid.UUID | None,
    actor_user_id: uuid.UUID | None,
    payload: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        event_type=event_type,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        payload=payload or {},
    )
    session.add(entry)
    await session.flush()
    return entry
