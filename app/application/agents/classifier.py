from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.state import EmailAgentState
from app.infrastructure.database.models import EmailMessage
from app.infrastructure.llm.base import LLMClient


class ClassifierAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm

    async def run(self, state: EmailAgentState) -> EmailAgentState:
        classification = await self.llm.classify_email(state["subject"], state["body"])
        email = await self.session.get(EmailMessage, state["email_id"])
        if email is not None:
            email.category = classification.category.value
            email.classification_confidence = classification.confidence
            email.classification_explanation = classification.explanation
        return {
            **state,
            "category": classification.category,
            "confidence": classification.confidence,
            "explanation": classification.explanation,
        }

    def graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("classify", self.run)
        builder.set_entry_point("classify")
        builder.add_edge("classify", END)
        return builder.compile()
