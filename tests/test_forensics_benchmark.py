from research.forensics_benchmark import run_deterministic
from server import _inject_mid_pipeline_fault
from src.models import StepInput, StepOutput
from src.pipeline.base import Pipeline, PipelineStep


def test_benchmark_reports_train_test_metrics_and_baselines():
    report = run_deterministic()
    assert report["cases"] == 48
    assert report["train_cases"] == 36
    assert report["test_cases"] == 12
    metrics = report["test_metrics"]
    for key in ("root_top1_accuracy", "root_top3_accuracy", "failure_precision", "failure_recall", "false_positive_rate"):
        assert 0.0 <= metrics[key] <= 1.0
    assert report["tuning"]["chosen"]["threshold"] in (0.6, 0.7, 0.8)


def test_benchmark_preserves_case_level_evidence():
    report = run_deterministic()
    assert report["test_rows"]
    assert all("ps" in row and "rcc" in row and "candidate_ranking" in row for row in report["test_rows"])


def test_controlled_fault_mutates_only_target_output_before_downstream_step():
    untouched = StepOutput(data={"summary": "clean output"})
    assert _inject_mid_pipeline_fault("classification", untouched, "extraction", "clinical") is untouched
    assert untouched.data == {"summary": "clean output"}

    class Extraction(PipelineStep):
        def __init__(self):
            super().__init__("extraction")

        def execute(self, step_input: StepInput) -> StepOutput:
            return StepOutput(data={"facts": ["supported fact"], "assertions": ["supported fact"]})

    class Classification(PipelineStep):
        def __init__(self):
            super().__init__("classification")

        def execute(self, step_input: StepInput) -> StepOutput:
            return StepOutput(data={"received": step_input.data})

    pipeline = Pipeline("fault_hook_test")
    pipeline.add_step(Extraction())
    pipeline.add_step(Classification())
    pipeline.step_output_hook = lambda name, output: _inject_mid_pipeline_fault(
        name, output, "extraction", "clinical"
    )

    _, trace = pipeline.execute({"text": "source"})
    injected = trace.spans[0].output_data
    downstream_input = trace.spans[1].input_data
    assert any("confirmed acute myocardial infarction" in fact for fact in injected["facts"])
    assert downstream_input == injected
    assert "controlled_fault_injected" not in (trace.spans[1].output_data or {})
