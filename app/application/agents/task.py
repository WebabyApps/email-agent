from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.state import EmailAgentState
from app.domain.enums import ProposedActionType
from app.infrastructure.database.models import Task
from app.infrastructure.llm.base import LLMClient


class TaskAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm

    async def run(self, state: EmailAgentState) -> EmailAgentState:
        extraction = await self.llm.extract_task(state["subject"], state["body"])
        task = Task(
            organization_id=state["organization_id"],
            email_id=state["email_id"],
            title=extraction.title or state["subject"] or "Task from email",
            deadline=extraction.deadline,
            priority=extraction.priority,
            owner=extraction.owner,
        )
        self.session.add(task)
        actions = state.get("proposed_actions", [])
        actions.append(
            {
                "action_type": ProposedActionType.CREATE_TASK.value,
                "payload": {
                    "title": task.title,
                    "deadline": extraction.deadline.isoformat() if extraction.deadline else None,
                    "priority": extraction.priority,
                },
                "reason": "The message contains a task request.",
            }
        )
        return {**state, "task": extraction, "proposed_actions": actions}

    def graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("extract_task", self.run)
        builder.set_entry_point("extract_task")
        builder.add_edge("extract_task", END)
        return builder.compile()
