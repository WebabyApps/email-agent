import asyncio
import os

from app.application.services.auth import register_user
from app.application.services.emails import create_email
from app.infrastructure.database.session import AsyncSessionLocal, create_database_schema
from app.schemas.auth import UserCreate
from app.schemas.mail import EmailCreate


async def main() -> None:
    await create_database_schema()
    async with AsyncSessionLocal() as session:
        auth = await register_user(
            session,
            UserCreate(
                email=os.getenv("DEMO_EMAIL", "owner@example.com"),
                password=os.getenv("DEMO_PASSWORD", "ChangeMe123!"),
                full_name="Demo Owner",
                organization_name="Demo Office",
            ),
        )
        samples = [
            EmailCreate(
                subject="Faktura FV/2026/07/001 - termin platnosci 2026-07-20",
                sender="billing@vendor.example",
                recipients=[auth.user.email],
                body_text=(
                    "Faktura nr FV/2026/07/001. Kontrahent: Vendor Sp. z o.o. "
                    "NIP 123-456-78-90. Netto 1000,00 VAT 230,00 brutto 1230,00 PLN. "
                    "Termin platnosci 2026-07-20. Rachunek PL 12 1234 1234 1234 1234 1234 1234."
                ),
            ),
            EmailCreate(
                subject="Spotkanie statusowe 2026-07-21",
                sender="maria@customer.example",
                recipients=[auth.user.email],
                body_text="Meeting date 2026-07-21. Link: https://meet.google.com/abc-defg-hij",
            ),
            EmailCreate(
                subject="Pilne: przygotuj oferte do 2026-07-18",
                sender="lead@example.com",
                recipients=[auth.user.email],
                body_text="Prosze przygotuj oferte do 2026-07-18. Firma: LeadCo.",
            ),
        ]
        for sample in samples:
            await create_email(
                session,
                organization_id=auth.organization.id,
                actor_user_id=auth.user.id,
                data=sample,
            )


if __name__ == "__main__":
    asyncio.run(main())
