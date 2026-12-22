import hashlib
import io
import re
from pathlib import Path

import fitz
from PIL import Image

from maintidoc.schemas import ExtractedRecord


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def make_document_id(source_path: str | Path) -> str:
    normalized = str(Path(source_path).expanduser().resolve()).replace("\\", "/").lower()
    return "doc_" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]

def _ocr_page(page: fitz.Page, dpi: int = 200, language: str = "fra+eng") -> str:
    try:
        import pytesseract
    except ImportError as exc:
        raise RuntimeError("OCR demandé mais pytesseract n'est pas installé.") from exc

    pixmap = page.get_pixmap(dpi=dpi, alpha=False)
    image = Image.open(io.BytesIO(pixmap.tobytes("png")))
    return pytesseract.image_to_string(image, lang=language).strip()

def extract_pages(
    pdf: fitz.Document,
    source_path: str | Path = "",
    document_id: str = "document",
    document_sha256: str = "",
    document_version: str = "",
    acl_roles: list[str] | None = None,
    ocr_enabled: bool = True,
    min_text_chars: int = 30,
    ocr_language: str = "fra+eng",
) -> list[ExtractedRecord]:
    roles = acl_roles or ["technician", "supervisor"]
    records = []

    for page_index, page in enumerate(pdf):
        text = page.get_text("text").strip()
        extraction_method = "pymupdf"

        if ocr_enabled and len(re.sub(r"\s+", "", text)) < min_text_chars:
            try:
                ocr_text = _ocr_page(page, language=ocr_language)
                if len(ocr_text) > len(text):
                    text = ocr_text
                    extraction_method = "ocr"
            except (RuntimeError, OSError, ValueError) as exc:
                extraction_method = "pymupdf_ocr_unavailable"
                ocr_error = str(exc)
            else:
                ocr_error = None
        else:
            ocr_error = None

        if text:
            records.append(ExtractedRecord(
                document_id=document_id,
                document_sha256=document_sha256,
                document_version=document_version,
                source_path=str(source_path),
                element_id=f"p{page_index + 1:03d}_text_001",
                modality="text",
                page=page_index + 1,
                content=text,
                acl_roles=roles,
                metadata={
                    "extraction_method": extraction_method,
                    "ocr_error": ocr_error,
                    "page_width": float(page.rect.width),
                    "page_height": float(page.rect.height),
                },
            ))

    return records
