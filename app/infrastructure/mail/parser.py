from dataclasses import dataclass, field
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from typing import Any


@dataclass(frozen=True)
class ParsedAttachment:
    filename: str
    content_type: str
    content: bytes


@dataclass(frozen=True)
class ParsedEmail:
    provider_message_id: str | None = None
    uid: str | None = None
    thread_id: str | None = None
    subject: str = ""
    sender: str = ""
    recipients: list[str] = field(default_factory=list)
    cc: list[str] = field(default_factory=list)
    received_at: Any | None = None
    body_text: str = ""
    body_html: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    attachments: list[ParsedAttachment] = field(default_factory=list)


def parse_rfc822(raw_message: bytes, uid: str | None = None) -> ParsedEmail:
    message = BytesParser(policy=policy.default).parsebytes(raw_message)
    text_parts: list[str] = []
    html_parts: list[str] = []
    attachments: list[ParsedAttachment] = []

    for part in message.walk():
        content_disposition = part.get_content_disposition()
        content_type = part.get_content_type()
        filename = part.get_filename()
        if content_disposition == "attachment" or filename:
            payload = part.get_payload(decode=True) or b""
            attachments.append(
                ParsedAttachment(
                    filename=filename or "attachment.bin",
                    content_type=content_type,
                    content=payload,
                )
            )
            continue
        if content_type == "text/plain":
            text_parts.append(str(part.get_content()))
        elif content_type == "text/html":
            html_parts.append(str(part.get_content()))

    date_header = message.get("date")
    received_at = parsedate_to_datetime(date_header) if date_header else None
    return ParsedEmail(
        provider_message_id=message.get("message-id"),
        uid=uid,
        thread_id=message.get("thread-index") or message.get("references"),
        subject=message.get("subject", ""),
        sender=message.get("from", ""),
        recipients=[value.strip() for value in message.get_all("to", [])],
        cc=[value.strip() for value in message.get_all("cc", [])],
        received_at=received_at,
        body_text="\n".join(text_parts).strip(),
        body_html="\n".join(html_parts).strip(),
        headers={key.lower(): str(value) for key, value in message.items()},
        attachments=attachments,
    )
