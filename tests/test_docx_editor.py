import base64
from io import BytesIO
from zipfile import ZipFile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from fastapi.testclient import TestClient
from lxml import etree

import server
from src.feedback.docx_editor import proofread_docx, NS


class FakeProofreader:
    def generate_json(self, *args, **kwargs):
        if args[0].startswith("WRITING_REVIEW"):
            return {"overall_score": 0.95, "issues": []}
        return {"edits": [
            {"original": "This are a test", "replacement": "This is a test", "reason": "Agreement"},
            {"original": "The table are correct", "replacement": "The table is correct", "reason": "Agreement"},
            {"original": "184 tests", "replacement": "194 tests", "reason": "Unsafe value change"},
        ]}


def make_fixture():
    document = Document()
    document.sections[0].left_margin = Inches(0.7)
    document.sections[0]._sectPr.find(qn("w:cols")).set(qn("w:num"), "2")
    heading = document.add_heading("Methods", level=1)
    heading.runs[0].font.size = Pt(22)
    paragraph = document.add_paragraph()
    paragraph.add_run("This ")
    paragraph.add_run("are").italic = True
    paragraph.add_run(" a test. We passed 184 tests.")
    document.add_table(rows=1, cols=1).cell(0, 0).text = "The table are correct."
    equation = document.add_paragraph()
    math = OxmlElement("m:oMath")
    math_run, math_text = OxmlElement("m:r"), OxmlElement("m:t")
    math_text.text = "x = 2"
    math_run.append(math_text)
    math.append(math_run)
    equation._p.append(math)
    document.add_paragraph("References")
    document.add_paragraph("[1] This are a test reference, 2026.")
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def test_preserves_original_package_and_complex_parts():
    original = make_fixture()
    result = proofread_docx(original, FakeProofreader())
    revised = base64.b64decode(result["docx_base64"])
    doc = Document(BytesIO(revised))
    assert doc.paragraphs[1].text == "This is a test. We passed 184 tests."
    assert any(run.italic and "is" in run.text for run in doc.paragraphs[1].runs)
    assert doc.tables[0].cell(0, 0).text == "The table is correct."
    assert doc.paragraphs[-1].text == "[1] This are a test reference, 2026."
    assert len(result["edits"]) == 2
    assert any(block.get("text") == "[1] This are a test reference, 2026." for block in result["preview_blocks"])
    assert any(block.get("rows") == [["The table is correct."]] for block in result["preview_blocks"])
    assert result["formatting_changes"]
    assert "194" not in result["corrected_text"]
    with ZipFile(BytesIO(original)) as before, ZipFile(BytesIO(revised)) as after:
        assert before.namelist() == after.namelist()
        for name in before.namelist():
            if name != "word/document.xml":
                assert before.read(name) == after.read(name)
        old_root = etree.fromstring(before.read("word/document.xml"))
        new_root = etree.fromstring(after.read("word/document.xml"))
        for expression in (".//m:oMath", ".//w:sectPr"):
            assert etree.tostring(old_root.xpath(expression, namespaces=NS)[0]) == etree.tostring(new_root.xpath(expression, namespaces=NS)[0])


def test_docx_api_returns_word_export(monkeypatch, tmp_path):
    from src.storage.database import Database
    monkeypatch.setattr(server, "Database", lambda: Database(str(tmp_path / "writing.db")))
    monkeypatch.setattr(server, "get_llm_provider", lambda **kwargs: FakeProofreader())
    response = TestClient(server.app).post("/api/documents/proofread-docx", content=make_fixture())
    assert response.status_code == 200
    result = response.json()
    assert result["source_format"] == "docx"
    assert base64.b64decode(result["docx_base64"]).startswith(b"PK")
    history = TestClient(server.app).get(f"/api/traces/{result['trace']['trace_id']}")
    assert history.status_code == 200
    assert history.json()["final_document"]["title"] == "Writing review history"


def test_bad_document_export_is_rejected():
    response = TestClient(server.app).post("/api/documents/export-docx-pdf", json={"docx_base64": "not base64"})
    assert response.status_code == 400


def test_formatting_cleanup_can_be_disabled():
    result = proofread_docx(make_fixture(), FakeProofreader(), normalize_formatting=False)
    revised = Document(BytesIO(base64.b64decode(result["docx_base64"])))
    assert revised.paragraphs[0].runs[0].font.size == Pt(22)
    assert not result["formatting_changes"]


def test_only_protected_content_cannot_be_marked_fully_checked():
    document = Document()
    document.add_paragraph("References")
    document.add_paragraph("[1] An untouched reference, 2026.")
    output = BytesIO()
    document.save(output)
    result = proofread_docx(output.getvalue(), FakeProofreader())
    assert result["status"] == "needs_review"
    assert result["quality"]["parts_passed"] == 0


def test_pdf_endpoint_receives_the_corrected_word_file(monkeypatch):
    result = proofread_docx(make_fixture(), FakeProofreader())
    def convert(data):
        doc = Document(BytesIO(data))
        assert "This is a test" in doc.paragraphs[1].text
        assert doc.tables[0].cell(0, 0).text == "The table is correct."
        return b"%PDF-1.4 fixture"
    monkeypatch.setattr(server, "convert_docx_pdf", convert)
    response = TestClient(server.app).post("/api/documents/export-docx-pdf", json={"docx_base64": result["docx_base64"]})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "corrected-paper.pdf" in response.headers["content-disposition"]


def test_pdf_converter_failure_keeps_word_export_available(monkeypatch):
    def unavailable(data):
        raise RuntimeError("Word is not available")
    monkeypatch.setattr(server, "convert_docx_pdf", unavailable)
    response = TestClient(server.app).post("/api/documents/export-docx-pdf", json={"docx_base64": base64.b64encode(make_fixture()).decode()})
    assert response.status_code == 503
    assert "Word" in response.json()["detail"]
