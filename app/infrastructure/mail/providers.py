import asyncio
import imaplib
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.security import secret_cipher
from app.infrastructure.database.models import MailAccount
from app.infrastructure.mail.parser import ParsedEmail, parse_rfc822


class MailProviderClient(Protocol):
    async def fetch_new_messages(self, last_uid: str | None = None) -> list[ParsedEmail]: ...


@dataclass(frozen=True)
class IMAPConfig:
    host: str
    username: str
    password: str
    port: int = 993
    mailbox: str = "INBOX"


class IMAPProvider:
    def __init__(self, config: IMAPConfig) -> None:
        self.config = config

    async def fetch_new_messages(self, last_uid: str | None = None) -> list[ParsedEmail]:
        return await asyncio.to_thread(self._fetch_sync, last_uid)

    def _fetch_sync(self, last_uid: str | None) -> list[ParsedEmail]:
        with imaplib.IMAP4_SSL(self.config.host, self.config.port) as client:
            client.login(self.config.username, self.config.password)
            client.select(self.config.mailbox)
            criteria = "ALL" if last_uid is None else f"UID {int(last_uid) + 1}:*"
            status, data = client.uid("search", None, criteria)
            if status != "OK" or not data or not data[0]:
                return []
            messages: list[ParsedEmail] = []
            for uid_bytes in data[0].split():
                uid = uid_bytes.decode()
                fetch_status, fetch_data = client.uid("fetch", uid, "(RFC822)")
                if fetch_status != "OK":
                    continue
                raw = next(
                    (part[1] for part in fetch_data if isinstance(part, tuple) and part[1]),
                    b"",
                )
                if raw:
                    messages.append(parse_rfc822(raw, uid=uid))
            return messages


class GmailProvider:
    def __init__(self, access_token: str) -> None:
        self.access_token = access_token

    async def fetch_new_messages(self, last_uid: str | None = None) -> list[ParsedEmail]:
        headers = {"Authorization": f"Bearer {self.access_token}"}
        params = {"maxResults": 10, "labelIds": "INBOX"}
        if last_uid:
            params["q"] = f"newer:{last_uid}"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                "https://gmail.googleapis.com/gmail/v1/users/me/messages",
                headers=headers,
                params=params,
            )
            response.raise_for_status()
            message_ids = [item["id"] for item in response.json().get("messages", [])]
            parsed: list[ParsedEmail] = []
            for message_id in message_ids:
                raw_response = await client.get(
                    f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{message_id}",
                    headers=headers,
                    params={"format": "raw"},
                )
                raw_response.raise_for_status()
                raw_value = raw_response.json().get("raw", "")
                import base64

                raw = base64.urlsafe_b64decode(raw_value + "=" * (-len(raw_value) % 4))
                parsed.append(parse_rfc822(raw, uid=message_id))
            return parsed


class MicrosoftGraphProvider:
    def __init__(self, access_token: str) -> None:
        self.access_token = access_token

    async def fetch_new_messages(self, last_uid: str | None = None) -> list[ParsedEmail]:
        headers = {"Authorization": f"Bearer {self.access_token}"}
        params = {"$top": 10, "$orderby": "receivedDateTime desc"}
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                "https://graph.microsoft.com/v1.0/me/mailFolders/inbox/messages",
                headers=headers,
                params=params,
            )
            response.raise_for_status()
            parsed: list[ParsedEmail] = []
            for item in response.json().get("value", []):
                body = item.get("body", {})
                parsed.append(
                    ParsedEmail(
                        provider_message_id=item.get("id"),
                        uid=item.get("id"),
                        thread_id=item.get("conversationId"),
                        subject=item.get("subject", ""),
                        sender=item.get("from", {}).get("emailAddress", {}).get("address", ""),
                        recipients=[
                            recipient.get("emailAddress", {}).get("address", "")
                            for recipient in item.get("toRecipients", [])
                        ],
                        received_at=item.get("receivedDateTime"),
                        body_text=body.get("content", "") if body.get("contentType") == "text" else "",
                        body_html=body.get("content", "") if body.get("contentType") == "html" else "",
                        headers={"internetMessageId": item.get("internetMessageId", "")},
                    )
                )
            return parsed


class MailProviderFactory:
    @staticmethod
    def from_account(account: MailAccount) -> MailProviderClient:
        credentials = {
            key: secret_cipher.decrypt(value)
            for key, value in account.encrypted_credentials.items()
            if isinstance(value, str) and value
        }
        if account.provider == "gmail":
            return GmailProvider(credentials["access_token"])
        if account.provider == "microsoft":
            return MicrosoftGraphProvider(credentials["access_token"])
        return IMAPProvider(
            IMAPConfig(
                host=credentials["host"],
                username=credentials["username"],
                password=credentials["password"],
                port=int(credentials.get("port", 993)),
                mailbox=credentials.get("mailbox", "INBOX"),
            )
        )
