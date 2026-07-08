from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.state import EmailAgentState
from app.domain.enums import ProposedActionType
from app.infrastructure.llm.base import LLMClient


class ContractAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm

    async def run(self, state: EmailAgentState) -> EmailAgentState:
        risks = await self.llm.analyze_contract(state["subject"], state["body"])
        actions = state.get("proposed_actions", [])
        for risk in risks:
            actions.append(
                {
                    "action_type": ProposedActionType.APPLY_LABEL.value,
                    "payload": {"label": "Contracts", "risk": risk.severity},
                    "reason": f"{risk.title}: {risk.explanation}",
                }
            )
        return {**state, "contract_risks": risks, "proposed_actions": actions}

    def graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("analyze_contract", self.run)
        builder.set_entry_point("analyze_contract")
        builder.add_edge("analyze_contract", END)
        return builder.compile()
