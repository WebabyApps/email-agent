import asyncio
import csv
import io
import zipfile


async def extract_attachment_text(filename: str, content_type: str, content: bytes) -> str:
    lowered = filename.lower()
    if lowered.endswith(".txt") or content_type.startswith("text/"):
        return content.decode("utf-8", errors="ignore")
    if lowered.endswith(".csv"):
        return await asyncio.to_thread(_csv_text, content)
    if lowered.endswith(".xlsx"):
        return await asyncio.to_thread(_xlsx_text, content)
    if lowered.endswith(".docx"):
        return await asyncio.to_thread(_docx_text, content)
    if lowered.endswith(".pdf") or content_type == "application/pdf":
        return await asyncio.to_thread(_pdf_text, content)
    if lowered.endswith((".png", ".jpg", ".jpeg", ".tiff", ".tif")):
        return await asyncio.to_thread(_ocr_image, content)
    if lowered.endswith(".zip"):
        return await asyncio.to_thread(_zip_text, content)
    return ""


def _csv_text(content: bytes) -> str:
    text = content.decode("utf-8", errors="ignore")
    rows = csv.reader(io.StringIO(text))
    return "\n".join(" | ".join(row) for row in rows)


def _xlsx_text(content: bytes) -> str:
    from openpyxl import load_workbook

    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    lines: list[str] = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(values_only=True):
            values = [str(value) for value in row if value is not None]
            if values:
                lines.append(" | ".join(values))
    return "\n".join(lines)


def _docx_text(content: bytes) -> str:
    from docx import Document

    document = Document(io.BytesIO(content))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def _pdf_text(content: bytes) -> str:
    import pdfplumber

    text: list[str] = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text.append(page_text)
    return "\n".join(text).strip()


def _ocr_image(content: bytes) -> str:
    from PIL import Image
    import pytesseract

    image = Image.open(io.BytesIO(content))
    return pytesseract.image_to_string(image)


def _zip_text(content: bytes) -> str:
    lines: list[str] = []
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        for name in archive.namelist():
            if name.endswith("/"):
                continue
            with archive.open(name) as item:
                sample = item.read()
            lines.append(f"--- {name} ---")
            lines.append(sample[:50_000].decode("utf-8", errors="ignore"))
    return "\n".join(lines)
