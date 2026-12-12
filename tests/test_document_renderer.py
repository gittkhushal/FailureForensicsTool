from src.models.trace_models import Trace, Span
from src.presentation.document_renderer import render_verified_document


def test_financial_document_uses_only_verified_claims():
    trace = Trace(trace_id="t1", pipeline_name="test")
    trace.add_span(Span(
        span_id="s1", trace_id="t1", step_name="extraction", step_index=0,
        output_data={"evidence_claims": [
            {"claim": "Revenue was $842.5 million.", "source_quote": "Revenue was $842.5 million.", "verified": True},
            {"claim": "The company is bankrupt.", "source_quote": "", "verified": False},
        ]},
    ))

    document = render_verified_document(trace, "financial")

    assert document["status"] == "verified"
    assert document["title"] == "Financial Brief"
    assert document["verified_claim_count"] == 1
    assert "bankrupt" not in document["content_markdown"]


def test_document_requires_verified_evidence():
    trace = Trace(trace_id="t1", pipeline_name="test")
    document = render_verified_document(trace, "clinical")

    assert document["status"] == "needs_review"
