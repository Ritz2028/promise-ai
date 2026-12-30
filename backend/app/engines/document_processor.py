"""
Document Processing Engine for PROMISE.AI.

Handles PDF validation, page-by-page text extraction with PyMuPDF,
multi-column reading-order reconstruction, and OCR fallback for scanned PDFs.
"""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

MAX_DEFAULT_MB = 25
MIN_TEXT_THRESHOLD_PER_PAGE = 40  # Below this, attempt OCR fallback if available.
PDF_MAGIC = b"%PDF-"


class DocumentProcessingError(ValueError):
    """Raised when an uploaded document fails validation or extraction."""


@dataclass
class ExtractedPage:
    page: int  # 1-indexed
    text: str
    char_count: int
    used_ocr: bool = False


@dataclass
class ProcessedDocument:
    filename: str
    page_count: int
    sha256: str
    file_size_bytes: int
    used_ocr: bool = False
    pages: list[ExtractedPage] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def as_json_pages(self) -> list[dict]:
        return [
            {
                "page": p.page,
                "text": p.text,
                "char_count": p.char_count,
                "used_ocr": p.used_ocr,
            }
            for p in self.pages
        ]


def validate_pdf_bytes(data: bytes, filename: str, max_mb: int = MAX_DEFAULT_MB) -> None:
    if not filename or not filename.lower().endswith(".pdf"):
        raise DocumentProcessingError("Only PDF files (.pdf) are supported.")
    if not data:
        raise DocumentProcessingError("Uploaded file is empty.")
    max_bytes = max_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise DocumentProcessingError(
            f"File exceeds maximum allowed size of {max_mb} MB."
        )
    if not data[:1024].lstrip().startswith(PDF_MAGIC):
        raise DocumentProcessingError(
            "Invalid PDF header. The file does not appear to be a valid PDF document."
        )


def _sort_blocks_multicolumn(page: fitz.Page) -> str:
    """
    Extract text blocks respecting reading order across single- and multi-column layouts.
    Uses simple x-bucket clustering when blocks fall cleanly into columns.
    """
    blocks = page.get_text("blocks")
    text_blocks = [b for b in blocks if len(b) >= 7 and b[6] == 0 and str(b[4]).strip()]
    if not text_blocks:
        return page.get_text("text") or ""

    page_width = float(page.rect.width) or 612.0
    mid_x = page_width * 0.48

    left_blocks = []
    right_blocks = []
    wide_blocks = []

    for b in text_blocks:
        x0, y0, x1, y1, text = b[0], b[1], b[2], b[3], str(b[4]).strip()
        width = x1 - x0
        if width > page_width * 0.58:
            wide_blocks.append((y0, x0, text))
        elif x0 < mid_x and x1 < page_width * 0.56:
            left_blocks.append((y0, x0, text))
        elif x0 >= page_width * 0.42:
            right_blocks.append((y0, x0, text))
        else:
            wide_blocks.append((y0, x0, text))

    # Only apply two-column ordering if both sides have meaningful blocks.
    if len(left_blocks) >= 2 and len(right_blocks) >= 2:
        wide_blocks.sort(key=lambda t: (t[0], t[1]))
        left_blocks.sort(key=lambda t: (t[0], t[1]))
        right_blocks.sort(key=lambda t: (t[0], t[1]))
        top_wide = [t[2] for t in wide_blocks if t[0] < min(left_blocks[0][0], right_blocks[0][0])]
        bottom_wide = [t[2] for t in wide_blocks if t[0] >= max(left_blocks[-1][0], right_blocks[-1][0])]
        middle_wide = [
            t[2]
            for t in wide_blocks
            if t[2] not in top_wide and t[2] not in bottom_wide
        ]
        ordered = (
            top_wide
            + [t[2] for t in left_blocks]
            + [t[2] for t in right_blocks]
            + middle_wide
            + bottom_wide
        )
        return "\n\n".join(ordered)

    text_blocks.sort(key=lambda b: (round(b[1], 1), round(b[0], 1)))
    return "\n\n".join(str(b[4]).strip() for b in text_blocks)


def _try_ocr_page(page: fitz.Page) -> Optional[str]:
    """Optional OCR fallback via pytesseract + Pillow if installed."""
    try:
        import io
        from PIL import Image
        import pytesseract

        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        text = pytesseract.image_to_string(img)
        return text.strip() if text else None
    except Exception as exc:
        logger.debug("OCR fallback unavailable or failed: %s", exc)
        return None


def extract_pdf(file_path: Path | str, max_mb: int = MAX_DEFAULT_MB) -> ProcessedDocument:
    path = Path(file_path)
    if not path.exists():
        raise DocumentProcessingError(f"File not found: {path.name}")

    raw_bytes = path.read_bytes()
    validate_pdf_bytes(raw_bytes, path.name, max_mb=max_mb)

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    warnings: list[str] = []
    extracted_pages: list[ExtractedPage] = []
    any_ocr = False

    try:
        doc = fitz.open(stream=raw_bytes, filetype="pdf")
    except Exception as exc:
        raise DocumentProcessingError(f"Malformed PDF document: {exc}") from exc

    try:
        if doc.needs_pass:
            raise DocumentProcessingError("Password-protected PDFs are not supported.")

        page_count = len(doc)
        if page_count == 0:
            raise DocumentProcessingError("PDF contains zero pages.")

        for idx in range(page_count):
            page = doc[idx]
            page_num = idx + 1
            text = _sort_blocks_multicolumn(page).strip()
            used_ocr = False

            if len(text) < MIN_TEXT_THRESHOLD_PER_PAGE:
                ocr_text = _try_ocr_page(page)
                if ocr_text and len(ocr_text) > len(text):
                    text = ocr_text
                    used_ocr = True
                    any_ocr = True
                elif len(text) == 0:
                    warnings.append(
                        f"Page {page_num} appears scanned or image-only; OCR engine not available."
                    )

            extracted_pages.append(
                ExtractedPage(
                    page=page_num,
                    text=text,
                    char_count=len(text),
                    used_ocr=used_ocr,
                )
            )
    finally:
        doc.close()

    return ProcessedDocument(
        filename=path.name,
        page_count=len(extracted_pages),
        sha256=sha256,
        file_size_bytes=len(raw_bytes),
        used_ocr=any_ocr,
        pages=extracted_pages,
        warnings=warnings,
    )


def compute_bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
