import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email_id: uuid.UUID | None
    invoice_number: str
    tax_id: str
    contractor_name: str
    net_amount: float
    vat_amount: float
    gross_amount: float
    due_date: datetime | None
    bank_account: str
    currency: str
    duplicate_of_id: uuid.UUID | None


class MeetingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email_id: uuid.UUID | None
    title: str
    starts_at: datetime | None
    ends_at: datetime | None
    attendees: list[str]
    location: str
    meeting_url: str
    calendar_synced: bool


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email_id: uuid.UUID | None
    title: str
    deadline: datetime | None
    priority: str
    owner: str
    completed: bool


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    period: str
    title: str
    content: dict[str, Any]
    created_at: datetime


class ProposedActionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email_id: uuid.UUID | None
    action_type: str
    status: str
    payload: dict[str, Any]
    reason: str
    created_at: datetime


class DashboardStats(BaseModel):
    emails: int
    invoices: int
    meetings: int
    tasks: int
    contacts: int
    unread_emails: int
    requires_reply: int
    top_senders: list[dict[str, Any]]
    category_counts: list[dict[str, Any]]
