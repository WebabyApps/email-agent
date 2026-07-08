import time
from typing import Literal

import structlog
from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.agents.classifier import ClassifierAgent
from app.application.agents.contract import ContractAgent
from app.application.agents.customer import CustomerAgent
from app.application.agents.invoice import InvoiceAgent
from app.application.agents.meeting import MeetingAgent
from app.application.agents.notification import NotificationAgent
from app.application.agents.reporting import ReportingAgent
from app.application.agents.state import EmailAgentState
from app.application.agents.task import TaskAgent
from app.core.metrics import actions_created_total, agent_run_seconds, emails_processed_total
from app.domain.enums import EmailCategory, ProposedActionStatus
from app.infrastructure.database.models import EmailMessage, ProposedAction
from app.infrastructure.llm.base import LLMClient
from app.infrastructure.vector.store import VectorStore


logger = structlog.get_logger(__name__)


class SupervisorAgent:
    def __init__(self, session: AsyncSession, llm: LLMClient, vector_store: VectorStore) -> None:
        self.session = session
        self.llm = llm
        self.vector_store = vector_store
        self.classifier = ClassifierAgent(session, llm)
        self.invoice = InvoiceAgent(session, llm)
        self.meeting = MeetingAgent(session, llm)
        self.task = TaskAgent(session, llm)
        self.customer = CustomerAgent(session, llm)
        self.contract = ContractAgent(session, llm)
        self.reporting = ReportingAgent(session, llm)
        self.notification = NotificationAgent(session, llm)

    async def run(self, email_id) -> EmailAgentState:
        graph = self._build_graph()
        started = time.monotonic()
        state = await graph.ainvoke({"email_id": email_id, "proposed_actions": [], "errors": []})
        agent_run_seconds.observe(time.monotonic() - started)
        category = state.get("category", EmailCategory.UNKNOWN)
        emails_processed_total.labels(category=category.value).inc()
        return state

    def _build_graph(self):
        builder = StateGraph(EmailAgentState)
        builder.add_node("load_email", self.load_email)
        builder.add_node("classifier", self.classifier.run)
        builder.add_node("invoice", self.invoice.run)
        builder.add_node("meeting", self.meeting.run)
        builder.add_node("task", self.task.run)
        builder.add_node("customer", self.customer.run)
        builder.add_node("contract", self.contract.run)
        builder.add_node("reporting", self.reporting.run)
        builder.add_node("notification", self.notification.run)
        builder.add_node("persist_actions", self.persist_actions)
        builder.add_node("index_email", self.index_email)
        builder.add_edge(START, "load_email")
        builder.add_edge("load_email", "classifier")
        builder.add_conditional_edges(
            "classifier",
            self.route_after_classification,
            {
                "invoice": "invoice",
                "meeting": "meeting",
                "task": "task",
                "customer": "customer",
                "contract": "contract",
                "reporting": "reporting",
            },
        )
        for node in ("invoice", "meeting", "task", "customer", "contract"):
            builder.add_edge(node, "reporting")
        builder.add_edge("reporting", "notification")
        builder.add_edge("notification", "persist_actions")
        builder.add_edge("persist_actions", "index_email")
        builder.add_edge("index_email", END)
        return builder.compile()

    async def load_email(self, state: EmailAgentState) -> EmailAgentState:
        email = await self.session.get(EmailMessage, state["email_id"])
        if email is None:
            raise ValueError("Email not found")
        body = email.body_text or email.body_html
        return {
            **state,
            "organization_id": email.organization_id,
            "subject": email.subject,
            "body": body,
            "sender": email.sender,
        }

    def route_after_classification(
        self, state: EmailAgentState
    ) -> Literal["invoice", "meeting", "task", "customer", "contract", "reporting"]:
        category = state.get("category", EmailCategory.UNKNOWN)
        if category == EmailCategory.INVOICE:
            return "invoice"
        if category == EmailCategory.MEETING:
            return "meeting"
        if category in {EmailCategory.TASK, EmailCategory.IMPORTANT, EmailCategory.SUPPORT}:
            return "task"
        if category in {EmailCategory.CUSTOMER, EmailCategory.OFFER}:
            return "customer"
        if category == EmailCategory.CONTRACT:
            return "contract"
        return "reporting"

    async def persist_actions(self, state: EmailAgentState) -> EmailAgentState:
        for action in state.get("proposed_actions", []):
            self.session.add(
                ProposedAction(
                    organization_id=state["organization_id"],
                    email_id=state["email_id"],
                    action_type=str(action["action_type"]),
                    status=ProposedActionStatus.PENDING.value,
                    payload=dict(action.get("payload") or {}),
                    reason=str(action.get("reason") or ""),
                )
            )
            actions_created_total.labels(action_type=str(action["action_type"])).inc()
        return state

    async def index_email(self, state: EmailAgentState) -> EmailAgentState:
        email = await self.session.get(EmailMessage, state["email_id"])
        if email is None:
            return state
        try:
            point_id = await self.vector_store.upsert_email(
                organization_id=state["organization_id"],
                email_id=state["email_id"],
                subject=state["subject"],
                sender=state["sender"],
                body=state["body"],
                category=email.category,
            )
            email.qdrant_point_id = point_id
        except Exception as exc:
            logger.warning("qdrant_index_failed", email_id=str(state["email_id"]), error=str(exc))
            errors = state.get("errors", [])
            errors.append("qdrant_index_failed")
            return {**state, "errors": errors}
        return state
