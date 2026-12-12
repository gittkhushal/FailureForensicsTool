from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfWriter

import server


def test_docx_upload_preserves_paragraphs_and_tables():
    doc = Document()
    doc.add_paragraph("Abstract")
    doc.add_paragraph("A complete paper body " * 500)
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "184 tests passed"
    stream = BytesIO()
    doc.save(stream)
    response = TestClient(server.app).post(
        "/api/documents/parse?filename=paper.docx", content=stream.getvalue()
    )
    assert response.status_code == 200
    assert "184 tests passed" in response.json()["text"]
    assert response.json()["char_count"] > 4000


def test_blank_pdf_requests_ocr():
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    stream = BytesIO()
    writer.write(stream)
    response = TestClient(server.app).post(
        "/api/documents/parse?filename=paper.pdf", content=stream.getvalue()
    )
    assert response.status_code == 400
    assert "OCR" in response.json()["detail"]


def test_full_paper_review_detects_late_missing_reference():
    text = "Abstract\nIntroduction\n" + "Research content. " * 1000 + "\nA result [7].\nReferences\n[1] A reference"
    response = TestClient(server.app).post("/api/documents/review-paper", json={"text": text})
    assert response.status_code == 200
    document = response.json()["final_document"]
    assert "[7]" in document["content_markdown"]
    assert document["status"] == "review"


def test_unsupported_upload_is_rejected():
    response = TestClient(server.app).post("/api/documents/parse?filename=paper.exe", content=b"abc")
    assert response.status_code == 400
