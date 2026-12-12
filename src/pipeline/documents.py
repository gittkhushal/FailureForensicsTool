"""Bounded, in-memory document ingestion. Original files are never persisted."""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_DOCUMENT_CHARS = 250_000


def parse_document(data: bytes, filename: str) -> dict:
    if not data or len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Choose a nonempty file smaller than 10 MB.")
    extension = Path(filename).suffix.lower()
    blocks = []
    warnings = []
    if extension == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise ValueError("Upload an unencrypted PDF.")
        if len(reader.pages) > 100:
            raise ValueError("The document limit is 100 pages.")
        for index, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            if text.strip():
                blocks.append({"location": f"Page {index}", "text": text})
            else:
                warnings.append(f"Page {index} has no extractable text; OCR may be required.")
        warnings.append("PDF reading order, equations, and multi-column tables may require manual review.")
    elif extension == ".docx":
        from docx import Document
        with ZipFile(BytesIO(data)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 50 * 1024 * 1024:
                raise ValueError("Expanded Word document exceeds the 50 MB limit.")
        doc = Document(BytesIO(data))
        for index, element in enumerate(doc.iter_inner_content(), 1):
            text = element.text if hasattr(element, "text") else "\n".join(
                " | ".join(cell.text for cell in row.cells) for row in element.rows
            )
            if text.strip():
                blocks.append({"location": f"Block {index}", "text": text})
        warnings.append("Word pagination, equations, headers, and text boxes are not fully represented in extracted text.")
    elif extension in {".txt", ".md", ".csv", ".json"}:
        blocks.append({"location": "Document", "text": data.decode("utf-8-sig", errors="replace")})
    else:
        raise ValueError("Supported files: PDF, DOCX, TXT, Markdown, CSV, and JSON. Legacy .doc is not supported.")
    text = "\n\n".join(block["text"] for block in blocks)
    if not text.strip():
        raise ValueError("No readable text found. For a scanned PDF, run OCR first.")
    if len(text) > MAX_DOCUMENT_CHARS:
        raise ValueError("Extracted text exceeds 250,000 characters; split the document first.")
    return {"filename": Path(filename).name, "text": text, "blocks": blocks,
            "char_count": len(text), "warnings": warnings}
