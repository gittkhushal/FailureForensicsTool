import pytest

from src.evaluation.writing_checks import agreement_issues, apply_suggestions
from src.feedback.proofreading import proofread
from src.pipeline.smart_input import PRESET_TEMPLATES


class CleanReviewer:
    def generate_json(self, prompt, **kwargs):
        if prompt.startswith("WRITING_REVIEW"):
            return {"overall_score": 0.95, "issues": []}
        return {"corrected_text": prompt.split("\nSOURCE:\n", 1)[1]}


@pytest.mark.parametrize("stage", ["draft", "repair"])
def test_clinical_report_keeps_symptoms_even_if_reviewer_approves(stage):
    source = next(item["text"] for item in PRESET_TEMPLATES.values() if item["domain"] == "clinical")

    class SymptomRewrite(CleanReviewer):
        reviewed = False

        def generate_json(self, prompt, **kwargs):
            if prompt.startswith("WRITING_REVIEW"):
                if stage == "repair" and not self.reviewed:
                    self.reviewed = True
                    return {"overall_score": 0.5, "issues": [{"original": "chest pressure",
                            "replacement": "chest pain", "reason": "Spelling"}]}
                return super().generate_json(prompt, **kwargs)
            result = super().generate_json(prompt, **kwargs)
            if stage == "draft":
                result["corrected_text"] = result["corrected_text"].replace("chest pressure", "chest pain")
            return result

    result = proofread(source, SymptomRewrite())
    assert result["corrected_text"] == source
    assert not result["edits"]
    assert result["status"] == "completed"
    assert result["quality"]["parts_passed"] == 1
    assert not result["remaining_issues"]
    assert any(item.get("requires_review") for item in result["rejected_edits"])


def test_model_can_fix_spelling_and_agreement_without_changing_facts():
    source = "the nodes runs. We recieve a refund."
    class Rewrite(CleanReviewer):
        def generate_json(self, prompt, **kwargs):
            if prompt.startswith("WRITING_REVIEW"):
                return super().generate_json(prompt, **kwargs)
            return {"corrected_text": "The nodes run. We receive a loan."}

    result = proofread(source, Rewrite())
    assert result["corrected_text"] == "The nodes run. We receive a refund."
    assert result["status"] == "completed"


@pytest.mark.parametrize("source, expected", [
    ("Distributed systems is useful.", "Distributed systems are useful."),
    ("They allows uploads.", "They allow uploads."),
    ("Students often finds mistakes.", "Students often find mistakes."),
    ("This project present a system.", "This project presents a system."),
    ("The application divide files.", "The application divides files."),
    ("Each layer have a role.", "Each layer has a role."),
    ("The storage nodes runs independently.", "The storage nodes run independently."),
    ("Verification should detects changes.", "Verification should detect changes."),
    ("It does not means recovery.", "It does not mean recovery."),
    ("The final report should uses consistent wording.", "The final report should use consistent wording."),
    ("The system should be available.", "The system should be available."),
    ("The system does not maintain replicated copies.", "The system does not maintain replicated copies."),
    ("The same destination..", "The same destination."),
    ("Wait... then retry.", "Wait... then retry."),
    ('The example says "systems is".', 'The example says "systems is".'),
    ("We preserve 150 nodes, 1,048,576 bytes, SHA-256 and O(log n) [1].", "We preserve 150 nodes, 1,048,576 bytes, SHA-256 and O(log n) [1]."),
])
def test_known_errors_and_clean_controls(source, expected):
    result = proofread(source, CleanReviewer())
    assert result["corrected_text"] == expected
    assert result["status"] == "completed"


def test_review_finds_missed_error_and_targeted_repair_is_verified():
    class Reviewer:
        def generate_json(self, prompt, **kwargs):
            if prompt.startswith("WRITING_REVIEW"):
                if "CANDIDATE:\nAn apple are red." in prompt:
                    return {"overall_score": 0.5, "issues": [{"original": "An apple are", "replacement": "An apple is", "reason": "Singular subject"}]}
                return {"overall_score": 0.95, "issues": []}
            return {"corrected_text": "An apple are red."}
    result = proofread("An apple are red.", Reviewer())
    assert result["corrected_text"] == "An apple is red."
    assert result["quality"]["repair_attempts"] == 1
    assert result["chunk_results"][0]["repair_history"][0]["accepted"]
    assert result["chunk_results"][0]["root_cause"]
    assert result["status"] == "completed"


def test_regressing_repair_is_rejected_and_remaining_errors_are_exposed():
    class Reviewer:
        reviews = 0
        def generate_json(self, prompt, **kwargs):
            if prompt.startswith("WRITING_REVIEW"):
                self.reviews += 1
                return {"overall_score": 0.5 if self.reviews == 1 else 0.3,
                        "issues": [{"original": "apple are" if self.reviews == 1 else "apple is", "replacement": "apple is" if self.reviews == 1 else "apple are", "reason": "Check agreement"}]}
            return {"corrected_text": "An apple are red."}
    result = proofread("An apple are red.", Reviewer())
    assert result["corrected_text"] == "An apple are red."
    assert result["status"] == "needs_review"
    assert not result["chunk_results"][0]["repair_history"][0]["accepted"]
    assert result["remaining_issues"]


def test_surrounding_punctuation_is_validated():
    text = "The same destination."
    corrected, edits, rejected = apply_suggestions(text, [{"original": "same destination", "replacement": "same destination."}])
    assert corrected == text
    assert not edits
    assert "punctuation" in rejected[0]["reason"]


def test_units_and_modal_qualifications_are_protected():
    for original, replacement in (("250 ms", "250 seconds"), ("may improve", "will improve"), ("does not replicate", "does replicate")):
        source = "The system " + original + "."
        corrected, edits, rejected = apply_suggestions(source, [{"original": original, "replacement": replacement}])
        assert corrected == source
        assert not edits
        assert rejected


def test_whole_text_response_handles_repeated_words_with_source_offsets():
    class Reviewer(CleanReviewer):
        def generate_json(self, prompt, **kwargs):
            if prompt.startswith("WRITING_REVIEW"):
                return super().generate_json(prompt, **kwargs)
            return {"corrected_text": "A cat is small. A dog is friendly."}
    result = proofread("A cat are small. A dog are friendly.", Reviewer())
    assert result["corrected_text"] == "A cat is small. A dog is friendly."
    assert len(result["edits"]) == 2
    assert result["edits"][0]["start"] != result["edits"][1]["start"]


def test_judge_outage_is_not_a_zero_semantic_score():
    class OfflineJudge:
        def generate_json(self, *args, **kwargs):
            raise ConnectionError("judge offline")
    result = proofread("A correct sentence.", CleanReviewer(), judge_llm=OfflineJudge())
    assert result["status"] == "partial"
    assert result["trace"]["final_score"] is None
    assert result["failures"][0]["failure_type"] == "llm_error"
    assert result["corrected_text"] == "A correct sentence."


def test_invalid_judge_schema_cannot_approve_a_document():
    class BadJudge:
        def generate_json(self, *args, **kwargs):
            return {"score": "perfect"}
    result = proofread("A correct sentence.", CleanReviewer(), judge_llm=BadJudge())
    assert result["status"] == "partial"
    assert result["quality"]["parts_passed"] == 0


def test_invalid_reviewer_anchor_gets_one_bounded_validation_retry():
    class RetryingJudge:
        calls = 0
        def generate_json(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return {"overall_score": 0.5, "issues": [{"original": "absent text", "replacement": "different text"}]}
            return {"overall_score": 0.95, "issues": []}
    judge = RetryingJudge()
    result = proofread("A correct sentence.", CleanReviewer(), judge_llm=judge)
    assert result["status"] == "completed"
    assert judge.calls == 2
    review_span = result["chunk_results"][0]["trace"]["spans"][1]
    assert "VALIDATION RETRY" in review_span["prompt"]
    assert review_span["raw_response"]
