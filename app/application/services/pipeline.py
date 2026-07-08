import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents import SupervisorAgent
from app.infrastructure.llm import build_llm_client
from app.infrastructure.vector import VectorStore


async def process_email(session: AsyncSession, email_id: uuid.UUID) -> dict[str, object]:
    supervisor = SupervisorAgent(session, build_llm_client(), VectorStore())
    state = await supervisor.run(email_id)
    await session.commit()
    return dict(state)
