"""Extract raw text from PDF, image (OCR) or TXT uploads."""
from __future__ import annotations

import io

from pypdf import PdfReader


def extract_text(file_bytes: bytes, filename: str) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        return _from_pdf(file_bytes)
    if name.endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff")):
        return _from_image(file_bytes)
    return file_bytes.decode("utf-8", errors="ignore")


def _from_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    pages = [(p.extract_text() or "") for p in reader.pages]
    text = "\n".join(pages).strip()
    if len(text) < 30:
        return ("[No selectable text found. This looks like a scanned PDF. "
                "Upload each page as an image (PNG/JPG) so OCR can read it, "
                "or paste the text manually.]")
    return text


def _from_image(data: bytes) -> str:
    try:
        import pytesseract
        from PIL import Image

        img = Image.open(io.BytesIO(data))
        return pytesseract.image_to_string(img).strip()
    except Exception as exc:  # Tesseract binary missing, etc.
        return (f"[OCR failed: {exc}. Install the Tesseract OCR engine "
                "(see README) or paste the report text manually.]")
