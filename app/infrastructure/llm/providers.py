import json
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.domain.enums import EmailCategory
from app.infrastructure.llm.base import (
    Classification,
    ContactExtraction,
    ContractRisk,
    InvoiceExtraction,
    MeetingExtraction,
    TaskExtraction,
)
from app.infrastructure.llm.rules import RuleBasedLLM


class OpenAICompatibleLLM:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str | None,
        model: str,
        default_headers: dict[str, str] | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.default_headers = default_headers or {}
        self.fallback = RuleBasedLLM()

    async def classify_email(self, subject: str, body: str) -> Classification:
        payload = await self._json_task(
            "Classify the email into one category and return JSON.",
            {
                "subject": subject,
                "body": body,
                "categories": [category.value for category in EmailCategory],
                "schema": {"category": "string", "confidence": "number", "explanation": "string"},
            },
        )
        try:
            return Classification(
                category=EmailCategory(payload["category"]),
                confidence=float(payload.get("confidence", 0.5)),
                explanation=str(payload.get("explanation", "")),
            )
        except (KeyError, ValueError, TypeError):
            return await self.fallback.classify_email(subject, body)

    async def extract_invoice(self, subject: str, body: str) -> InvoiceExtraction:
        payload = await self._json_task(
            "Extract invoice data from the email and return JSON only.",
            {"subject": subject, "body": body},
        )
        fallback = await self.fallback.extract_invoice(subject, body)
        return InvoiceExtraction(
            invoice_number=str(payload.get("invoice_number") or fallback.invoice_number),
            tax_id=str(payload.get("tax_id") or fallback.tax_id),
            contractor_name=str(payload.get("contractor_name") or fallback.contractor_name),
            net_amount=_float(payload.get("net_amount"), fallback.net_amount),
            vat_amount=_float(payload.get("vat_amount"), fallback.vat_amount),
            gross_amount=_float(payload.get("gross_amount"), fallback.gross_amount),
            due_date=fallback.due_date,
            bank_account=str(payload.get("bank_account") or fallback.bank_account),
            currency=str(payload.get("currency") or fallback.currency),
        )

    async def extract_meeting(self, subject: str, body: str) -> MeetingExtraction:
        return await self.fallback.extract_meeting(subject, body)

    async def extract_task(self, subject: str, body: str) -> TaskExtraction:
        return await self.fallback.extract_task(subject, body)

    async def extract_contact(self, sender: str, body: str) -> ContactExtraction:
        return await self.fallback.extract_contact(sender, body)

    async def analyze_contract(self, subject: str, body: str) -> list[ContractRisk]:
        return await self.fallback.analyze_contract(subject, body)

    async def summarize_report(self, title: str, sections: dict[str, object]) -> str:
        payload = await self._json_task(
            "Summarize the business report in one concise paragraph and return JSON.",
            {"title": title, "sections": sections, "schema": {"summary": "string"}},
        )
        summary = payload.get("summary")
        if isinstance(summary, str) and summary:
            return summary
        return await self.fallback.summarize_report(title, sections)

    @retry(wait=wait_exponential(multiplier=0.5, min=0.5, max=4), stop=stop_after_attempt(3))
    async def _json_task(self, system_prompt: str, input_payload: dict[str, Any]) -> dict[str, Any]:
        headers = dict(self.default_headers)
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": json.dumps(input_payload, ensure_ascii=False)},
                    ],
                    "response_format": {"type": "json_object"},
                    "temperature": 0.1,
                },
            )
            response.raise_for_status()
            data = response.json()
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return parsed if isinstance(parsed, dict) else {}


def _float(value: object, fallback: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback
