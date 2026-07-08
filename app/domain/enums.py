from enum import StrEnum


class EmailCategory(StrEnum):
    INVOICE = "Invoice"
    MEETING = "Meeting"
    TASK = "Task"
    CUSTOMER = "Customer"
    OFFER = "Offer"
    CONTRACT = "Contract"
    MARKETING = "Marketing"
    SPAM = "Spam"
    NEWSLETTER = "Newsletter"
    SUPPORT = "Support"
    IMPORTANT = "Important"
    UNKNOWN = "Unknown"


class MailProvider(StrEnum):
    GMAIL = "gmail"
    MICROSOFT = "microsoft"
    IMAP = "imap"


class UserRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class ReportPeriod(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class ProposedActionStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"


class ProposedActionType(StrEnum):
    APPLY_LABEL = "apply_label"
    ARCHIVE_EMAIL = "archive_email"
    CREATE_CALENDAR_EVENT = "create_calendar_event"
    CREATE_TASK = "create_task"
    SEND_REPLY = "send_reply"
    MOVE_INVOICE = "move_invoice"
    DELETE_SPAM = "delete_spam"
