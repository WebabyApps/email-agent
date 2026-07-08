from langgraph.graph import END, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.state import EmailAgentState
from app.domain.enums import ProposedActionType
from app.infrastructure.database.models import Invoice
from app.infrastructure.llm.base import LLMClient


class InvoiceAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm

    async def run(self, state: EmailAgentState) -> EmailAgentState:
        extraction = await self.llm.extract_invoice(state["subject"], state["body"])
        duplicate = None
        if extraction.invoice_number:
            duplicate = await self.session.scalar(
                select(Invoice)
                .where(Invoice.organization_id == state["organization_id"])
                .where(Invoice.invoice_number == extraction.invoice_number)
                .limit(1)
            )
        invoice = Invoice(
            organization_id=state["organization_id"],
            email_id=state["email_id"],
            invoice_number=extraction.invoice_number,
            tax_id=extraction.tax_id,
            contractor_name=extraction.contractor_name,
            net_amount=extraction.net_amount,
            vat_amount=extraction.vat_amount,
            gross_amount=extraction.gross_amount,
            due_date=extraction.due_date,
            bank_account=extraction.bank_account,
            currency=extraction.currency,
            duplicate_of_id=duplicate.id if duplicate else None,
        )
        self.session.add(invoice)
        actions = state.get("proposed_actions", [])
        actions.append(
            {
                "action_type": ProposedActionType.MOVE_INVOICE.value,
                "payload": {"label": "Invoices", "duplicate": duplicate is not None},
                "reason": "Invoice data was extracted from the email.",
            }
        )
        return {**state, "invoice": extraction, "proposed_actions": actions}

    def graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("extract_invoice", self.run)
        builder.set_entry_point("extract_invoice")
        builder.add_edge("extract_invoice", END)
        return builder.compile()
