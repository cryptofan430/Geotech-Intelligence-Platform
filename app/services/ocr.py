from __future__ import annotations

import io

import fitz
import pytesseract
from PIL import Image

from app.config import settings
from app.services.pdf_reader import PDFDocument, PageContent


def _configure_tesseract() -> None:
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd


def ocr_image(image: Image.Image) -> str:
    _configure_tesseract()
    return pytesseract.image_to_string(image, lang=settings.ocr_lang)


def ocr_pdf_page(pdf_path: str, page_index: int, dpi: int = 200) -> str:
    doc = fitz.open(pdf_path)
    page = doc[page_index]
    pix = page.get_pixmap(dpi=dpi)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    text = ocr_image(image)
    doc.close()
    return text.strip()


def enrich_with_ocr(pdf_path: str, document: PDFDocument) -> PDFDocument:
    updated_pages: list[PageContent] = []

    for page in document.pages:
        if page.is_scanned or not page.text:
            ocr_text = ocr_pdf_page(pdf_path, page.page_number - 1)
            updated_pages.append(
                PageContent(page_number=page.page_number, text=ocr_text or page.text, is_scanned=True)
            )
        else:
            updated_pages.append(page)

    full_text = "\n\n".join(f"--- Page {p.page_number} ---\n{p.text}" for p in updated_pages if p.text)
    return PDFDocument(
        filename=document.filename,
        pages=updated_pages,
        full_text=full_text,
        needs_ocr=document.needs_ocr,
    )
