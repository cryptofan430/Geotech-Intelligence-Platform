from __future__ import annotations

from dataclasses import dataclass

import fitz
import pdfplumber


@dataclass
class PageContent:
    page_number: int
    text: str
    is_scanned: bool


@dataclass
class PDFDocument:
    filename: str
    pages: list[PageContent]
    full_text: str
    needs_ocr: bool


def _page_needs_ocr(text: str, min_chars: int = 40) -> bool:
    cleaned = "".join(ch for ch in text if ch.isalnum())
    return len(cleaned) < min_chars


def read_pdf(path: str, filename: str) -> PDFDocument:
    pages: list[PageContent] = []

    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            pages.append(PageContent(page_number=i, text=text.strip(), is_scanned=_page_needs_ocr(text)))

    if not any(p.text for p in pages):
        doc = fitz.open(path)
        for i, page in enumerate(doc, start=1):
            text = page.get_text().strip()
            pages.append(PageContent(page_number=i, text=text, is_scanned=_page_needs_ocr(text)))
        doc.close()

    full_text = "\n\n".join(f"--- Page {p.page_number} ---\n{p.text}" for p in pages if p.text)
    needs_ocr = any(p.is_scanned for p in pages) or not full_text.strip()

    return PDFDocument(filename=filename, pages=pages, full_text=full_text, needs_ocr=needs_ocr)
