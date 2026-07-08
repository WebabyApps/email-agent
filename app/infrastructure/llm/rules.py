import re
from datetime import UTC, datetime, timedelta

from app.domain.enums import EmailCategory
from app.infrastructure.llm.base import (
    Classification,
    ContactExtraction,
    ContractRisk,
    InvoiceExtraction,
    MeetingExtraction,
    TaskExtraction,
)


class RuleBasedLLM:
    """Deterministic local provider used for development, tests and graceful fallback."""

    async def classify_email(self, subject: str, body: str) -> Classification:
        text = f"{subject}\n{body}".lower()
        rules: list[tuple[EmailCategory, list[str], float, str]] = [
            (EmailCategory.INVOICE, ["faktura", "invoice", "vat", "termin platnosci"], 0.92, "invoice keywords"),
            (EmailCategory.MEETING, ["spotkanie", "meeting", "calendar", "zoom", "teams", "meet.google"], 0.88, "meeting keywords"),
            (EmailCategory.TASK, ["proszę", "prosze", "przygotuj", "zadanie", "deadline", "do piatku"], 0.84, "task request keywords"),
            (EmailCategory.CONTRACT, ["umowa", "contract", "aneks", "podpis"], 0.86, "contract keywords"),
            (EmailCategory.CUSTOMER, ["lead", "klient", "customer", "oferta", "zapytanie"], 0.78, "customer intent keywords"),
            (EmailCategory.SPAM, ["wygrałeś", "wygrales", "lottery", "crypto bonus"], 0.94, "spam keywords"),
            (EmailCategory.NEWSLETTER, ["unsubscribe", "newsletter", "subskrypcja"], 0.82, "newsletter keywords"),
            (EmailCategory.SUPPORT, ["problem", "awaria", "support", "pomoc"], 0.8, "support keywords"),
            (EmailCategory.IMPORTANT, ["pilne", "urgent", "asap", "ważne", "wazne"], 0.79, "priority keywords"),
        ]
        for category, keywords, confidence, reason in rules:
            if any(keyword in text for keyword in keywords):
                return Classification(category=category, confidence=confidence, explanation=reason)
        return Classification(
            category=EmailCategory.UNKNOWN,
            confidence=0.42,
            explanation="no high-confidence business pattern matched",
        )

    async def extract_invoice(self, subject: str, body: str) -> InvoiceExtraction:
        text = f"{subject}\n{body}"
        number = _first_match(
            text,
            [
                r"(?:faktura|invoice)\s*(?:nr|no\.?|number)?\s*[:#-]?\s*([A-Z0-9/\-]+)",
                r"\bFV[\s/-]?([A-Z0-9/\-]+)\b",
            ],
        )
        tax_id = _first_match(text, [r"\bNIP[:\s-]*([0-9\-\s]{10,15})\b"])
        bank_account = _first_match(text, [r"\b(?:PL)?\s?([0-9]{2}(?:\s?[0-9]{4}){6})\b"])
        gross = _amount_after(text, ["brutto", "gross", "razem"])
        net = _amount_after(text, ["netto", "net"])
        vat = _amount_after(text, ["vat"])
        currency = "EUR" if " eur" in text.lower() else "PLN"
        due_date = _date_after(text, ["termin płatności", "termin platnosci", "due date", "payment due"])
        contractor = _first_match(text, [r"(?:kontrahent|contractor|sprzedawca)[:\s]+(.+)"])
        return InvoiceExtraction(
            invoice_number=number,
            tax_id=tax_id.replace(" ", "").replace("-", ""),
            contractor_name=contractor[:255],
            net_amount=net,
            vat_amount=vat,
            gross_amount=gross or round(net + vat, 2),
            due_date=due_date,
            bank_account=bank_account.replace(" ", ""),
            currency=currency,
        )

    async def extract_meeting(self, subject: str, body: str) -> MeetingExtraction:
        text = f"{subject}\n{body}"
        url = _first_match(text, [r"(https?://(?:[^\s>]+)?(?:zoom|teams|meet\.google)[^\s<]*)"])
        starts_at = _date_after(text, ["data", "date", "when", "termin"])
        attendees = sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)))
        return MeetingExtraction(
            title=subject[:255] or "Meeting",
            starts_at=starts_at,
            ends_at=starts_at + timedelta(hours=1) if starts_at else None,
            attendees=attendees,
            location="online" if url else "",
            meeting_url=url,
        )

    async def extract_task(self, subject: str, body: str) -> TaskExtraction:
        text = f"{subject}\n{body}"
        priority = "high" if re.search(r"\b(pilne|urgent|asap)\b", text, flags=re.I) else "normal"
        deadline = _date_after(text, ["do", "deadline", "termin"])
        title = subject if subject else _sentence(text)
        return TaskExtraction(title=title[:255], deadline=deadline, priority=priority, owner="")

    async def extract_contact(self, sender: str, body: str) -> ContactExtraction:
        email = _first_match(sender, [r"([\w.+-]+@[\w-]+\.[\w.-]+)"])
        name = sender.replace(f"<{email}>", "").replace(email, "").strip(" <>") or email
        company = _first_match(body, [r"(?:firma|company)[:\s]+(.+)"])
        status = "customer" if re.search(r"\b(klient|customer)\b", body, flags=re.I) else "lead"
        return ContactExtraction(email=email, name=name[:255], company=company[:255], status=status)

    async def analyze_contract(self, subject: str, body: str) -> list[ContractRisk]:
        text = f"{subject}\n{body}".lower()
        risks: list[ContractRisk] = []
        if "kara umowna" in text or "penalty" in text:
            risks.append(
                ContractRisk(
                    title="Contractual penalty",
                    severity="medium",
                    explanation="The message mentions a contractual penalty clause.",
                )
            )
        if "bez wypowiedzenia" in text or "without notice" in text:
            risks.append(
                ContractRisk(
                    title="Termination without notice",
                    severity="high",
                    explanation="The message references termination without a notice period.",
                )
            )
        return risks

    async def summarize_report(self, title: str, sections: dict[str, object]) -> str:
        non_empty = [name for name, value in sections.items() if value]
        if not non_empty:
            return f"{title}: no important business activity detected."
        return f"{title}: activity detected in {', '.join(non_empty)}."


def _first_match(text: str, patterns: list[str]) -> str:
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.I | re.M)
        if match:
            return match.group(1).strip()
    return ""


def _amount_after(text: str, labels: list[str]) -> float:
    for label in labels:
        pattern = rf"{label}\D{{0,20}}([0-9]+(?:[ ,.][0-9]{{3}})*(?:[,.][0-9]{{2}})?)"
        match = re.search(pattern, text, flags=re.I)
        if match:
            value = match.group(1).replace(" ", "").replace(",", ".")
            try:
                return float(value)
            except ValueError:
                return 0.0
    return 0.0


def _date_after(text: str, labels: list[str]) -> datetime | None:
    date_pattern = r"([0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{2}[./-][0-9]{2}[./-][0-9]{4})"
    for label in labels:
        match = re.search(rf"{label}\D{{0,30}}{date_pattern}", text, flags=re.I)
        if match:
            return _parse_date(match.group(1))
    match = re.search(date_pattern, text)
    return _parse_date(match.group(1)) if match else None


def _parse_date(value: str) -> datetime | None:
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            parsed = datetime.strptime(value, fmt).replace(tzinfo=UTC)
            return parsed
        except ValueError:
            continue
    return None


def _sentence(text: str) -> str:
    first = re.split(r"[.\n]", text.strip(), maxsplit=1)[0]
    return first or "Task from email"
