from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.state import EmailAgentState
from app.domain.enums import ProposedActionType
from app.infrastructure.database.models import Meeting
from app.infrastructure.llm.base import LLMClient


class MeetingAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm

    async def run(self, state: EmailAgentState) -> EmailAgentState:
        extraction = await self.llm.extract_meeting(state["subject"], state["body"])
        meeting = Meeting(
            organization_id=state["organization_id"],
            email_id=state["email_id"],
            title=extraction.title or state["subject"] or "Meeting",
            starts_at=extraction.starts_at,
            ends_at=extraction.ends_at,
            attendees=extraction.attendees,
            location=extraction.location,
            meeting_url=extraction.meeting_url,
        )
        self.session.add(meeting)
        actions = state.get("proposed_actions", [])
        actions.append(
            {
                "action_type": ProposedActionType.CREATE_CALENDAR_EVENT.value,
                "payload": {
                    "title": meeting.title,
                    "starts_at": extraction.starts_at.isoformat() if extraction.starts_at else None,
                    "meeting_url": extraction.meeting_url,
                },
                "reason": "Meeting details were recognized in the email.",
            }
        )
        return {**state, "meeting": extraction, "proposed_actions": actions}

    def graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("extract_meeting", self.run)
        builder.set_entry_point("extract_meeting")
        builder.add_edge("extract_meeting", END)
        return builder.compile()
