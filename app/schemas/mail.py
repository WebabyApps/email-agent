import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.enums import EmailCategory, MailProvider


class MailAccountCreate(BaseModel):
    provider: MailProvider = MailProvider.IMAP
    email_address: EmailStr
    credentials: dict[str, str] = Field(default_factory=dict)
    poll_interval: int = Field(default=300, ge=60, le=86_400)
    timezone: str = "Europe/Warsaw"
    language: str = "pl"
    enabled: bool = True


class MailAccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider: str
    email_address: EmailStr
    poll_interval: int
    timezone: str
    language: str
    enabled: bool
    last_sync_at: datetime | None


class EmailCreate(BaseModel):
    mail_account_id: uuid.UUID | None = None
    provider_message_id: str | None = None
    uid: str | None = None
    thread_id: str | None = None
    subject: str = ""
    sender: str = ""
    recipients: list[str] = Field(default_factory=list)
    cc: list[str] = Field(default_factory=list)
    received_at: datetime | None = None
    body_text: str = ""
    body_html: str = ""
    headers: dict[str, Any] = Field(default_factory=dict)


class EmailRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mail_account_id: uuid.UUID | None
    subject: str
    sender: str
    recipients: list[str]
    received_at: datetime | None
    category: str
    classification_confidence: float
    classification_explanation: str
    requires_reply: bool
    is_read: bool
    labels: list[str]
    created_at: datetime


class EmailDetail(EmailRead):
    body_text: str
    body_html: str
    headers: dict[str, Any]


class ReprocessRequest(BaseModel):
    email_id: uuid.UUID | None = None


class ApplyLabelsRequest(BaseModel):
    email_id: uuid.UUID
    labels: list[str] = Field(min_length=1)


class EmailSearchResult(BaseModel):
    email_id: uuid.UUID
    subject: str
    sender: str
    score: float
    snippet: str


class ClassificationResult(BaseModel):
    category: EmailCategory
    confidence: float = Field(ge=0, le=1)
    explanation: str
