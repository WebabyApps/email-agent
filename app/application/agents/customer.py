from langgraph.graph import END, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.state import EmailAgentState
from app.infrastructure.database.models import Contact
from app.infrastructure.llm.base import LLMClient


class CustomerAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm

    async def run(self, state: EmailAgentState) -> EmailAgentState:
        extraction = await self.llm.extract_contact(state["sender"], state["body"])
        if not extraction.email:
            return {**state, "contact": extraction}
        contact = await self.session.scalar(
            select(Contact)
            .where(Contact.organization_id == state["organization_id"])
            .where(Contact.email == extraction.email)
            .limit(1)
        )
        if contact is None:
            contact = Contact(
                organization_id=state["organization_id"],
                email=extraction.email,
                name=extraction.name,
                company=extraction.company,
                status=extraction.status,
            )
            self.session.add(contact)
        else:
            contact.name = extraction.name or contact.name
            contact.company = extraction.company or contact.company
            contact.status = extraction.status or contact.status
        return {**state, "contact": extraction}

    def graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("upsert_customer", self.run)
        builder.set_entry_point("upsert_customer")
        builder.add_edge("upsert_customer", END)
        return builder.compile()
