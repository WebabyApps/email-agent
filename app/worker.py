from urllib.parse import urlparse

import structlog
from arq import cron
from arq.connections import RedisSettings
from sqlalchemy import desc, select

from app.core.config import settings
from app.infrastructure.database.models import EmailMessage, MailAccount, now_utc
from app.infrastructure.database.session import AsyncSessionLocal
from app.infrastructure.mail import MailProviderFactory
from app.application.services.emails import ingest_parsed_email


logger = structlog.get_logger(__name__)


async def poll_mail_accounts(ctx) -> dict[str, int]:
    processed = 0
    skipped = 0
    async with AsyncSessionLocal() as session:
        accounts = await session.scalars(
            select(MailAccount).where(MailAccount.enabled.is_(True)).order_by(MailAccount.created_at)
        )
        for account in accounts:
            last_uid = await session.scalar(
                select(EmailMessage.uid)
                .where(EmailMessage.mail_account_id == account.id)
                .where(EmailMessage.uid.is_not(None))
                .order_by(desc(EmailMessage.created_at))
                .limit(1)
            )
            try:
                provider = MailProviderFactory.from_account(account)
                messages = await provider.fetch_new_messages(last_uid=last_uid)
            except Exception as exc:
                logger.warning(
                    "mail_poll_failed",
                    mail_account_id=str(account.id),
                    provider=account.provider,
                    error=str(exc),
                )
                skipped += 1
                continue
            for parsed in messages:
                if parsed.uid:
                    existing = await session.scalar(
                        select(EmailMessage.id)
                        .where(EmailMessage.organization_id == account.organization_id)
                        .where(EmailMessage.uid == parsed.uid)
                        .limit(1)
                    )
                    if existing:
                        skipped += 1
                        continue
                await ingest_parsed_email(
                    session,
                    organization_id=account.organization_id,
                    mail_account_id=account.id,
                    parsed=parsed,
                )
                processed += 1
            account.last_sync_at = now_utc()
        await session.commit()
    return {"processed": processed, "skipped": skipped}


def redis_settings_from_url(url: str) -> RedisSettings:
    parsed = urlparse(url)
    database = int(parsed.path.strip("/") or "0")
    return RedisSettings(
        host=parsed.hostname or "localhost",
        port=parsed.port or 6379,
        database=database,
        password=parsed.password,
    )


class WorkerSettings:
    functions = [poll_mail_accounts]
    cron_jobs = [cron(poll_mail_accounts, minute={0, 15, 30, 45}, run_at_startup=True)]
    redis_settings = redis_settings_from_url(settings.redis_url)
