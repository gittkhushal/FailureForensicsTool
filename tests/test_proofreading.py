from io import BytesIO

from pypdf import PdfReader
from src.feedback.proofreading import proofread, render_proofreading_pdf


def test_proofreading_applies_local_edits_and_blocks_number_changes():
    class Fake:
        def generate_json(self, *args, **kwargs):
            if args[0].startswith("WRITING_REVIEW"):
                return {"overall_score": 0.95, "issues": []}
            return {"edits": [
                {"original": "This are a test", "replacement": "This is a test", "reason": "Agreement"},
                {"original": "184 tests", "replacement": "194 tests", "reason": "Wrong suggestion"},
            ]}
    result = proofread("This are a test. We passed 184 tests.", Fake())
    assert result["corrected_text"] == "This is a test. We passed 184 tests."
    assert any("numeric" in item["reason"] for item in result["rejected_edits"])
    pdf = render_proofreading_pdf(result["corrected_text"], result["edits"])
    extracted = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert "This is a test" in extracted
    assert "Change List" in extracted


def test_failed_model_preserves_source():
    class Offline:
        def generate_json(self, *args, **kwargs):
            raise RuntimeError("offline")
    result = proofread("Original text.", Offline())
    assert result["corrected_text"] == "Original text."
    assert result["status"] == "partial"


def test_long_input_keeps_all_text_and_applies_the_final_part_edit():
    calls = []
    class Fake:
        def generate_json(self, prompt, **kwargs):
            calls.append(prompt)
            if prompt.startswith("WRITING_REVIEW"):
                return {"overall_score": 0.95, "issues": []}
            return {"edits": [{"original": "This are the ending", "replacement": "This is the ending", "reason": "Agreement"}]} if "This are the ending" in prompt else {"edits": []}
    source = "Document paragraph.\n\n" * 1300 + "This are the ending."
    result = proofread(source, Fake())
    assert len(calls) > 10
    assert result["corrected_text"] == source.replace("This are the ending", "This is the ending")
    assert result["status"] == "completed"
