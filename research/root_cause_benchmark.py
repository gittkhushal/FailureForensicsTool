"""Deterministic root-cause benchmark for PS/RCC.

Run with ``python -m research.root_cause_benchmark``. The benchmark does not
call an LLM. It evaluates the attribution formulas on traces whose injected
root cause and downstream score pattern are known exactly.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any
import uuid

from src.failure.propagation import PropagationAnalyzer
from src.failure.root_cause import RootCauseEngine
from src.models.failure_models import Failure, FailureType
from src.models.trace_models import Span, SpanStatus, Trace


STEP_NAMES = ("intake", "extraction", "classification", "summarization")


def build_case(root_index: int, root_score: float, cascade_drop: float, case_id: str,
               distractor_index: int | None = None) -> dict[str, Any]:
    """Create one known-cause trace and its failure record."""
    trace_id = f"benchmark-{case_id}"
    trace = Trace(trace_id=trace_id, pipeline_name="root_cause_benchmark")
    scores = [0.95] * len(STEP_NAMES)
    scores[root_index] = root_score
    if distractor_index is not None and distractor_index != root_index:
        scores[distractor_index] = 0.6
    for index in range(root_index + 1, len(scores)):
        distance = index - root_index
        scores[index] = max(0.1, root_score + cascade_drop * distance)

    for index, (name, score) in enumerate(zip(STEP_NAMES, scores)):
        trace.add_span(Span(
            span_id=f"{case_id}-span-{index}",
            trace_id=trace_id,
            step_name=name,
            step_index=index,
            input_data={"source": f"controlled case {case_id}"},
            output_data={"step": name, "controlled_score": score},
            confidence=0.9,
            judge_score=score,
            status=SpanStatus.FAILED if score < 0.7 else SpanStatus.SUCCESS,
        ))

    source = trace.spans[root_index]
    failure = Failure(
        failure_id=str(uuid.uuid4()),
        trace_id=trace_id,
        span_id=source.span_id,
        step_name=source.step_name,
        failure_type=FailureType.EXTRACTION_HALLUCINATION if source.step_name == "extraction" else FailureType.UNKNOWN,
        severity=1.0 - root_score,
        judge_score=root_score,
        description="Known controlled root-cause injection.",
        confirmed=True,
    )
    return {"trace": trace, "failure": failure, "root_index": root_index,
            "root_step": source.step_name, "scores": scores}


def evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    trace, failure = case["trace"], case["failure"]
    propagation = PropagationAnalyzer().analyze(failure, trace)
    root_cause = RootCauseEngine().analyze(failure, trace, propagation)
    candidates = root_cause.candidate_root_causes
    failed = [span for span in trace.spans if span.judge_score is not None and span.judge_score < 0.7]
    first_failed = failed[0].step_index if failed else None
    lowest_score = min(failed, key=lambda span: span.judge_score).step_index if failed else None
    last_failed = failed[-1].step_index if failed else None
    predicted = next((span.step_index for span in trace.spans if span.span_id == root_cause.root_span_id), None)
    return {
        "case_id": trace.trace_id,
        "true_root_step": case["root_step"],
        "true_root_index": case["root_index"],
        "scores": case["scores"],
        "predicted_root_step": root_cause.root_step_name,
        "predicted_root_index": predicted,
        "top1_correct": predicted == case["root_index"],
        "baseline_first_failed_correct": first_failed == case["root_index"],
        "baseline_lowest_score_correct": lowest_score == case["root_index"],
        "baseline_last_failed_correct": last_failed == case["root_index"],
        "rcc": root_cause.root_cause_confidence,
        "ps": propagation.overall_propagation_score,
        "downstream_failed_count": sum(1 for span in trace.spans
                                        if span.step_index > case["root_index"] and span.judge_score < 0.7),
        "candidate_ranking": [
            {"step": candidate.step_name, "confidence": candidate.confidence}
            for candidate in candidates
        ],
        "formula_components": propagation.formula_components,
    }


def _correlation(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    x_mean, y_mean = mean(xs), mean(ys)
    numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys))
    x_denominator = sum((x - x_mean) ** 2 for x in xs) ** 0.5
    y_denominator = sum((y - y_mean) ** 2 for y in ys) ** 0.5
    return round(numerator / (x_denominator * y_denominator), 4) if x_denominator and y_denominator else None


def run_benchmark() -> dict[str, Any]:
    cases = []
    case_number = 0
    for root_index in (1, 2, 3):
        for root_score in (0.25, 0.40, 0.55, 0.65):
            for cascade_drop in (0.08, -0.05):
                case_number += 1
                cases.append(evaluate_case(build_case(
                    root_index=root_index,
                    root_score=root_score,
                    cascade_drop=cascade_drop,
                    case_id=f"case-{case_number:02d}",
                    distractor_index=1 if root_index > 1 else None,
                )))

    total = len(cases)
    return {
        "benchmark": "deterministic_root_cause_v1",
        "cases_evaluated": total,
        "known_root_cause": True,
        "results": {
            "rcc_top1_accuracy": sum(item["top1_correct"] for item in cases) / total,
            "first_failed_accuracy": sum(item["baseline_first_failed_correct"] for item in cases) / total,
            "lowest_score_accuracy": sum(item["baseline_lowest_score_correct"] for item in cases) / total,
            "last_failed_accuracy": sum(item["baseline_last_failed_correct"] for item in cases) / total,
            "ps_downstream_failure_correlation": _correlation(
                [item["ps"] for item in cases],
                [item["downstream_failed_count"] for item in cases],
            ),
        },
        "interpretation": "Synthetic validation only. It tests formula behavior on controlled scores and does not establish real-world causal validity.",
        "cases": cases,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("research/results/root_cause_benchmark.json"))
    args = parser.parse_args()
    report = run_benchmark()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"benchmark": report["benchmark"], "cases_evaluated": report["cases_evaluated"], **report["results"]}, indent=2))


if __name__ == "__main__":
    main()
