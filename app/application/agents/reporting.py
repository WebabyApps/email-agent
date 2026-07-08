from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.state import EmailAgentState
from app.infrastructure.llm.base import LLMClient


class ReportingAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm

    async def run(self, state: EmailAgentState) -> EmailAgentState:
        sections = {
            "category": state.get("category"),
            "invoice": bool(state.get("invoice")),
            "meeting": bool(state.get("meeting")),
            "task": bool(state.get("task")),
            "contact": bool(state.get("contact")),
            "contract_risks": [risk.title for risk in state.get("contract_risks", [])],
        }
        return {**state, "report_sections": sections}

    def graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("summarize_business_event", self.run)
        builder.set_entry_point("summarize_business_event")
        builder.add_edge("summarize_business_event", END)
        return builder.compile()
