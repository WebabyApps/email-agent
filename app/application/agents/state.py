import uuid
from typing import Any, TypedDict

from app.domain.enums import EmailCategory
from app.infrastructure.llm.base import (
    ContactExtraction,
    ContractRisk,
    InvoiceExtraction,
    MeetingExtraction,
    TaskExtraction,
)


class EmailAgentState(TypedDict, total=False):
    organization_id: uuid.UUID
    email_id: uuid.UUID
    subject: str
    body: str
    sender: str
    category: EmailCategory
    confidence: float
    explanation: str
    invoice: InvoiceExtraction
    meeting: MeetingExtraction
    task: TaskExtraction
    contact: ContactExtraction
    contract_risks: list[ContractRisk]
    proposed_actions: list[dict[str, Any]]
    report_sections: dict[str, Any]
    errors: list[str]
