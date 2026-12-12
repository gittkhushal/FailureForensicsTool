from src.evaluation.grounding import audit_step_output, verify_claim, verify_claims, grounding_summary
from src.models import StepInput
from src.pipeline.extraction import ExtractionStep


def test_claim_requires_source_support():
    source = "Revenue was $842.5 million, an increase of 18.4% year-over-year."
    supported = verify_claim("Revenue was $842.5 million, an increase of 18.4% year-over-year.", source)
    unsupported = verify_claim("Revenue collapsed and the company is bankrupt.", source)

    assert supported["verified"] is True
    assert supported["source_quote"]
    assert unsupported["verified"] is False


def test_source_audit_detects_unsupported_step_claims():
    source = "Patient denies chest pain and fever. Plan is hydration and follow-up."
    summary = audit_step_output("summarization", {
        "key_findings": ["Patient has severe chest pain requiring ICU admission."]
    }, source)
    classification = audit_step_output("classification", {
        "category": "critical_emergency", "type": "confirmed_critical_incident"
    }, source)
    assert summary["unsupported"]
    assert classification["unsupported"]


def test_source_audit_accepts_supported_paraphrases_and_empty_findings():
    source = "Revenue rose 18.4%. One-time restructuring charge caused a GAAP loss."
    extraction = audit_step_output("extraction", {
        "facts": ["Revenue rose 18.4%.", "One-time restructuring charge caused a GAAP loss."]
    }, source)
    summary = audit_step_output("summarization", {"key_findings": []}, source)
    assert not extraction["unsupported"]
    assert summary["unsupported"] == []


def test_extraction_retries_and_keeps_only_grounded_claims():
    source = "Patient reports a mild tension headache after dehydration. " * 4

    class FakeLLM:
        model = "qwen2.5:1.5b"

        def __init__(self):
            self.calls = 0
            self.models = []

        def set_model(self, model):
            self.models.append(model)
            self.model = model

        def generate_json(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return {"facts": ["Patient requires emergency cardiac surgery."], "assertions": [], "confidence": 0.6}
            return {"facts": ["Patient reports a mild tension headache after dehydration."], "assertions": [], "confidence": 0.9}

    llm = FakeLLM()
    output = ExtractionStep(llm=llm).execute(StepInput(data={"document": source}))

    assert llm.calls == 2
    assert output.data["grounding"]["unverified_claims"] == 0
    assert output.data["facts"] == ["Patient reports a mild tension headache after dehydration."]
    assert "qwen2.5:7b-instruct" in llm.models


def test_empty_model_extraction_uses_source_grounded_fallback():
    source = "Revenue was $842.5 million and grew 18.4% year-over-year. " * 3

    class EmptyLLM:
        model = "qwen2.5:7b-instruct"
        def generate_json(self, *args, **kwargs):
            return {"entities": [], "facts": [], "assertions": [], "confidence": 0.7}

    output = ExtractionStep(llm=EmptyLLM()).execute(StepInput(data={"document": source}))

    assert output.data["grounding"]["total_claims"] > 0
    assert output.data["grounding"]["unverified_claims"] == 0
    assert output.data["facts"]
    assert any("$842.5" in claim for claim in output.data["facts"])


def test_initials_and_family_attribution():
    from src.evaluation.grounding import _sentences
    assert _sentences("Patient: Robert H. Miller. Vitals normal.")[0] == "Patient: Robert H. Miller."
    evidence = verify_claim(
        "Past medical history includes hypertension and a maternal grandfather's myocardial infarction.",
        "Past Medical History: Hypertension. Family history: maternal grandfather had myocardial infarction.",
        minimum_overlap=0.45,
    )
    assert not evidence["verified"]
    assert evidence["attribution_conflict"]
