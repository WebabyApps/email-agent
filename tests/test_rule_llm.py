import pytest

from app.domain.enums import EmailCategory
from app.infrastructure.llm.rules import RuleBasedLLM


@pytest.mark.asyncio
async def test_rule_llm_classifies_invoice() -> None:
    llm = RuleBasedLLM()
    result = await llm.classify_email(
        "Faktura FV/2026/07/001",
        "Kwota brutto 1230,00 PLN. Termin platnosci 2026-07-20.",
    )
    assert result.category == EmailCategory.INVOICE
    assert result.confidence > 0.8


@pytest.mark.asyncio
async def test_rule_llm_extracts_invoice_amounts() -> None:
    llm = RuleBasedLLM()
    invoice = await llm.extract_invoice(
        "Faktura nr FV/2026/07/001",
        "NIP 123-456-78-90 netto 1000,00 VAT 230,00 brutto 1230,00 PLN",
    )
    assert invoice.invoice_number == "FV/2026/07/001"
    assert invoice.tax_id == "1234567890"
    assert invoice.gross_amount == 1230.0
