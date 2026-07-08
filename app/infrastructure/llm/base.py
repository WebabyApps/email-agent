from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from app.domain.enums import EmailCategory


@dataclass(frozen=True)
class Classification:
    category: EmailCategory
    confidence: float
    explanation: str


@dataclass(frozen=True)
class InvoiceExtraction:
    invoice_number: str = ""
    tax_id: str = ""
    contractor_name: str = ""
    net_amount: float = 0.0
    vat_amount: float = 0.0
    gross_amount: float = 0.0
    due_date: datetime | None = None
    bank_account: str = ""
    currency: str = "PLN"


@dataclass(frozen=True)
class MeetingExtraction:
    title: str = ""
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    attendees: list[str] = field(default_factory=list)
    location: str = ""
    meeting_url: str = ""


@dataclass(frozen=True)
class TaskExtraction:
    title: str = ""
    deadline: datetime | None = None
    priority: str = "normal"
    owner: str = ""


@dataclass(frozen=True)
class ContactExtraction:
    email: str = ""
    name: str = ""
    company: str = ""
    status: str = "lead"


@dataclass(frozen=True)
class ContractRisk:
    title: str
    severity: str
    explanation: str


class LLMClient(Protocol):
    async def classify_email(self, subject: str, body: str) -> Classification: ...

    async def extract_invoice(self, subject: str, body: str) -> InvoiceExtraction: ...

    async def extract_meeting(self, subject: str, body: str) -> MeetingExtraction: ...

    async def extract_task(self, subject: str, body: str) -> TaskExtraction: ...

    async def extract_contact(self, sender: str, body: str) -> ContactExtraction: ...

    async def analyze_contract(self, subject: str, body: str) -> list[ContractRisk]: ...

    async def summarize_report(self, title: str, sections: dict[str, object]) -> str: ...
