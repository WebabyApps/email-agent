from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.state import EmailAgentState
from app.domain.enums import EmailCategory, ProposedActionType
from app.infrastructure.llm.base import LLMClient


class NotificationAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm

    async def run(self, state: EmailAgentState) -> EmailAgentState:
        actions = state.get("proposed_actions", [])
        category = state.get("category")
        if category == EmailCategory.SPAM:
            actions.append(
                {
                    "action_type": ProposedActionType.DELETE_SPAM.value,
                    "payload": {"label": "Spam"},
                    "reason": "The classifier marked this message as spam.",
                }
            )
        if category in {EmailCategory.IMPORTANT, EmailCategory.SUPPORT}:
            actions.append(
                {
                    "action_type": ProposedActionType.APPLY_LABEL.value,
                    "payload": {"label": "Urgent"},
                    "reason": "The message may need a fast human response.",
                }
            )
        return {**state, "proposed_actions": actions}

    def graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("propose_notifications", self.run)
        builder.set_entry_point("propose_notifications")
        builder.add_edge("propose_notifications", END)
        return builder.compile()
