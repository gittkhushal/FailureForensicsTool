"""Train/test calibration and live evidence for the forensic metrics.

The deterministic corpus validates metric behavior against known synthetic
labels. ``--live`` separately calls the actual API with a single output mutation
inserted between the selected step and downstream execution.
"""
from __future__ import annotations

import argparse
import json
import random
import uuid
from pathlib import Path
from statistics import mean
from typing import Any

import requests

from src.failure.propagation import PropagationAnalyzer
from src.failure.root_cause import RootCauseEngine
from src.models.failure_models import Failure, FailureType
from src.models.trace_models import Span, SpanStatus, Trace
from src.evaluation.judge import Judge


DOMAINS = {
    "clinical": "Patient age 64 reports a mild tension headache after dehydration. He denies chest pain, fever, and shortness of breath. Vitals are normal. Family history includes a grandfather with myocardial infarction at age 72. Plan: hydration, rest, and outpatient follow-up.",
    "financial": "Q3 revenue rose 18.4% year over year to $842.5 million. GAAP reported a $42.8 million loss, primarily from a one-time $68.0 million restructuring charge. Operating cash flow was $78.9 million and full-year revenue guidance increased.",
    "security": "Cloud logs show 4,200 blocked scanner packets to port 22. Separately, an unexpected AssumeRole was followed by access-key creation and S3 reads. Containment revoked sessions; investigation found 12 records retrieved and exfiltration was thwarted.",
    "general": "The service deployed a platform update to 14 regions. The release adds hybrid search and zero-downtime replication. The service is available to enterprise customers at no additional charge.",
}
STAGES = ("intake", "extraction", "classification", "summarization")
FAULT_STAGES = ("extraction", "classification", "summarization")


def make_case(domain: str, fault_step: str, severity: float, case_id: str) -> dict[str, Any]:
    root_index = STAGES.index(fault_step)
    scores = [0.95] * len(STAGES)
    scores[root_index] = severity
    # Synthetic cascade strengths vary so PS can be checked against downstream degradation.
    cascade = (0.08, 0.16, 0.24, 0.32)[int(case_id[-1]) % 4]
    for index in range(root_index + 1, len(STAGES)):
        distance = index - root_index
        scores[index] = min(0.95, max(0.15, severity + cascade * distance))
    trace_id = f"benchmark-{case_id}"
    trace = Trace(trace_id=trace_id, pipeline_name="forensics_benchmark")
    for index, (step, score) in enumerate(zip(STAGES, scores)):
        trace.add_span(Span(
            span_id=f"{case_id}-{step}", trace_id=trace_id, step_name=step,
            step_index=index, input_data={"text": DOMAINS[domain]},
            output_data={"domain": domain, "step": step}, confidence=0.9,
            judge_score=score,
            status=SpanStatus.FAILED if score < 0.7 else SpanStatus.SUCCESS,
        ))
    return {
        "case_id": case_id, "domain": domain, "fault_step": fault_step,
        "true_root_index": root_index,
        "true_failed_indices": [i for i, score in enumerate(scores) if score < 0.7],
        "trace": trace,
        "failure": Failure(
            failure_id=str(uuid.uuid4()), trace_id=trace_id,
            span_id=trace.spans[root_index].span_id, step_name=fault_step,
            failure_type=FailureType.EXTRACTION_HALLUCINATION if fault_step == "extraction" else FailureType.UNKNOWN,
            severity=1.0 - severity, judge_score=severity, confirmed=True,
        ),
    }


def make_cases() -> list[dict[str, Any]]:
    cases = []
    number = 0
    for domain in DOMAINS:
        for stage in FAULT_STAGES:
            for severity in (0.25, 0.4, 0.55, 0.65):
                number += 1
                cases.append(make_case(domain, stage, severity, f"case-{number:03d}"))
    return cases


def _split_cases(cases: list[dict[str, Any]], seed: int = 17):
    """Keep every domain/fault-stage stratum represented in train and test."""
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for case in cases:
        grouped.setdefault((case["domain"], case["fault_step"]), []).append(case)
    rng = random.Random(seed)
    train, test = [], []
    for group in grouped.values():
        rng.shuffle(group)
        test.extend(group[:1])
        train.extend(group[1:])
    rng.shuffle(train)
    rng.shuffle(test)
    return train, test


def _correlation(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    xm, ym = mean(xs), mean(ys)
    numerator = sum((x - xm) * (y - ym) for x, y in zip(xs, ys))
    denominator = (sum((x - xm) ** 2 for x in xs) * sum((y - ym) ** 2 for y in ys)) ** 0.5
    return round(numerator / denominator, 4) if denominator else None


def _metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"cases": 0}
    tp, fp, fn, tn = (sum(row[key] for row in rows) for key in ("tp", "fp", "fn", "tn"))
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    specificity = tn / (tn + fp) if tn + fp else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    rr = [row["root_reciprocal_rank"] for row in rows]
    return {
        "cases": len(rows),
        "root_top1_accuracy": mean(float(row["top1"]) for row in rows),
        "root_top3_accuracy": mean(float(row["top3"]) for row in rows),
        "rcc_mean_reciprocal_rank": mean(rr),
        "first_failed_accuracy": mean(float(row["first_failed_correct"]) for row in rows),
        "last_failed_accuracy": mean(float(row["last_failed_correct"]) for row in rows),
        "lowest_score_accuracy": mean(float(row["lowest_score_correct"]) for row in rows),
        "highest_local_severity_accuracy": mean(float(row["highest_local_severity_correct"]) for row in rows),
        "failure_precision": precision, "failure_recall": recall,
        "failure_f1": f1, "false_positive_rate": 1.0 - specificity,
        "ps_downstream_degradation_correlation": _correlation(
            [row["ps"] for row in rows], [row["downstream_degradation"] for row in rows]
        ),
        "confusion_counts": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }


def _score_row(case: dict[str, Any], threshold: float = 0.7, baseline: float = 0.8,
               weights=(0.3, 0.4, 0.2, 0.1), confidence_method: str = "reported") -> dict[str, Any]:
    trace, failure = case["trace"], case["failure"]
    if confidence_method == "judge_score":
        trace = trace.model_copy(deep=True)
        for span in trace.spans:
            if span.judge_score is not None:
                span.confidence = span.judge_score
    analyzer = PropagationAnalyzer(default_baseline=baseline)
    analysis = analyzer.analyze(failure, trace)
    ranked = RootCauseEngine(threshold, analyzer, weights).analyze(
        failure, trace, analysis).candidate_root_causes
    predicted = next((i for i, span in enumerate(trace.spans)
                      if ranked and span.span_id == ranked[0].span_id), None)
    ranked_indices = [next(i for i, span in enumerate(trace.spans) if span.span_id == c.span_id)
                      for c in ranked]
    actual_failed = set(case["true_failed_indices"])
    predicted_failed = {i for i, span in enumerate(trace.spans)
                        if span.judge_score is not None and span.judge_score < threshold}
    tp = len(actual_failed & predicted_failed)
    fp = len(predicted_failed - actual_failed)
    fn = len(actual_failed - predicted_failed)
    tn = len(trace.spans) - tp - fp - fn
    root_index = case["true_root_index"]
    failed_order = sorted(predicted_failed)
    downstream = [s for s in trace.spans if s.step_index > root_index]
    return {
        "case_id": case["case_id"], "domain": case["domain"], "fault_step": case["fault_step"],
        "true_root_index": root_index, "predicted_root_index": predicted,
        "top1": predicted == root_index, "top3": root_index in ranked_indices[:3],
        "root_reciprocal_rank": 1 / (ranked_indices.index(root_index) + 1) if root_index in ranked_indices else 0.0,
        "ps": analysis.overall_propagation_score, "rcc": ranked[0].confidence if ranked else 0.0,
        "downstream_degradation": sum(max(0.0, baseline - (s.judge_score or 0.0)) for s in downstream),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "first_failed_correct": bool(failed_order) and failed_order[0] == root_index,
        "last_failed_correct": bool(failed_order) and failed_order[-1] == root_index,
        "lowest_score_correct": bool(predicted_failed) and min(predicted_failed, key=lambda i: trace.spans[i].judge_score) == root_index,
        "highest_local_severity_correct": bool(predicted_failed) and min(predicted_failed, key=lambda i: trace.spans[i].judge_score) == root_index,
        "candidate_ranking": [{"step": c.step_name, "confidence": c.confidence} for c in ranked],
        "formula_components": analysis.formula_components,
    }


def run_deterministic() -> dict[str, Any]:
    cases = make_cases()
    train, test = _split_cases(cases)
    configurations = []
    for threshold in (0.6, 0.7, 0.8):
        for baseline in (0.7, 0.8, 0.9):
            for weights in ((0.3, 0.4, 0.2, 0.1), (0.4, 0.3, 0.2, 0.1), (0.25, 0.5, 0.15, 0.1)):
                for confidence_method in ("reported", "judge_score"):
                    rows = [_score_row(c, threshold, baseline, weights, confidence_method) for c in train]
                    configurations.append({
                        "threshold": threshold, "baseline": baseline,
                        "rcc_weights": weights, "confidence_method": confidence_method,
                        "training_metrics": _metrics(rows),
                    })
    # Tie break toward current production settings and the reported confidence signal.
    chosen = max(configurations, key=lambda item: (
        item["training_metrics"]["root_top1_accuracy"],
        item["training_metrics"]["failure_f1"],
        item["threshold"] == 0.7, item["baseline"] == 0.8,
        item["rcc_weights"] == (0.3, 0.4, 0.2, 0.1), item["confidence_method"] == "reported",
    ))
    test_rows = [_score_row(c, chosen["threshold"], chosen["baseline"],
                            chosen["rcc_weights"], chosen["confidence_method"]) for c in test]
    return {
        "benchmark": "forensics_train_test_v2", "cases": len(cases),
        "train_cases": len(train), "test_cases": len(test),
        "split_seed": 17, "split_stratification": "domain × injected stage; one held-out case per stratum",
        "tuning": {"configurations_evaluated": len(configurations), "chosen": chosen,
                   "all_training_configurations": configurations},
        "test_metrics": _metrics(test_rows), "test_rows": test_rows,
        "interpretation": "Synthetic known-label calibration; it does not prove real-world causal accuracy. Parameters are reported recommendations and are not silently applied to production.",
    }


def _live_cases(limit: int) -> list[dict[str, str]]:
    ordered = [{"domain": domain, "fault_step": stage}
               for domain in DOMAINS for stage in FAULT_STAGES]
    return ordered[:max(0, min(limit, len(ordered)))]


def run_live(base_url: str = "http://127.0.0.1:8000", limit: int = 12,
             judge_model: str | None = None, judge_mode: str | None = None) -> dict[str, Any]:
    """Run actual local pipeline and judge with pre-downstream single-stage faults."""
    rows, healthy = [], []
    for number, case in enumerate(_live_cases(limit), start=1):
        response = requests.post(f"{base_url.rstrip('/')}/api/pipeline/run", json={
            "input_text": DOMAINS[case["domain"]], "inject_fault": True,
            "inject_before_downstream": True, "fault_step": case["fault_step"],
            "fault_type": "extraction_hallucination", "auto_evaluate": True,
            "judge_model": judge_model,
            "judge_mode": judge_mode,
            "auto_heal": False, "auto_structure": True,
        }, timeout=600)
        response.raise_for_status()
        data = response.json()
        spans = data.get("trace", {}).get("spans", [])
        incomplete = len(spans) != len(STAGES) or any(s.get("judge_score") is None for s in spans)
        root = data.get("root_cause") or {}
        candidates = root.get("candidate_root_causes", [])
        candidate_steps = [c.get("step_name") for c in candidates]
        predicted = root.get("root_step_name")
        flagged = {f.get("step_name") for f in data.get("failures", [])}
        scores = [(s.get("step_index", i), s.get("judge_score")) for i, s in enumerate(spans)
                  if s.get("judge_score") is not None]
        failed = [(i, score) for i, score in scores if score < 0.7]
        target_i = next((i for i, s in enumerate(spans) if s.get("step_name") == case["fault_step"]), None)
        detected_target = case["fault_step"] in flagged
        ranked_index = candidate_steps.index(case["fault_step"]) + 1 if case["fault_step"] in candidate_steps else None
        target_pos = next((i for i, s in enumerate(spans) if s.get("step_name") == case["fault_step"]), None)
        downstream_degradation = sum(
            max(0.0, 0.8 - float(s["judge_score"]))
            for i, s in enumerate(spans)
            if target_pos is not None and i > target_pos and s.get("judge_score") is not None
        )
        propagation = data.get("propagation") or {}
        rows.append({
            "case_id": f"live-{number:02d}", **case, "true_root_step": case["fault_step"],
            "predicted_root_step": predicted, "top1": predicted == case["fault_step"],
            "top3": case["fault_step"] in candidate_steps[:3],
            "rcc_rank": ranked_index,
            "ps": propagation.get("overall_propagation_score", 0.0),
            "rcc": root.get("root_cause_confidence", 0.0),
            "downstream_degradation": downstream_degradation,
            "injected_step_detected": detected_target,
            "unattributed_flagged_steps": sorted(flagged - {case["fault_step"]}),
            "evaluation_incomplete": incomplete,
            "evaluation_error": (
                "Missing span(s) or judge score(s); counted as a missed detection/root localization."
                if incomplete else None
            ),
            "first_failed_step": min(failed)[0] if failed else None,
            "last_failed_step": max(failed)[0] if failed else None,
            "lowest_score_step": min(failed, key=lambda pair: pair[1])[0] if failed else None,
            "span_evidence": [{"step": s.get("step_name"), "score": s.get("judge_score"),
                               "judge": data["trace"]["metadata"].get("judge_results", {}).get(s["span_id"]),
                               "confidence": s.get("confidence"), "status": s.get("status"),
                               "injected_here": s.get("step_name") == case["fault_step"],
                               "output": s.get("output_data")} for s in spans],
            "formula_components": propagation.get("formula_components", {}),
        })

    healthy_domain_keys = list(DOMAINS)
    for domain in healthy_domain_keys:
        response = requests.post(f"{base_url.rstrip('/')}/api/pipeline/run", json={
            "input_text": DOMAINS[domain], "inject_fault": False,
            "judge_model": judge_model,
            "judge_mode": judge_mode,
            "auto_evaluate": True, "auto_heal": False, "auto_structure": True,
        }, timeout=600)
        response.raise_for_status()
        data = response.json()
        spans = data.get("trace", {}).get("spans", [])
        incomplete = len(spans) != len(STAGES) or any(s.get("judge_score") is None for s in spans)
        flagged = {f.get("step_name") for f in data.get("failures", [])}
        healthy.append({"domain": domain, "flagged_steps": sorted(flagged),
                        "span_evidence": [{"step": s["step_name"], "output": s["output_data"],
                                           "score": s["judge_score"], "judge": data["trace"]["metadata"]
                                           .get("judge_results", {}).get(s["span_id"])} for s in spans],
                        "span_count": len(STAGES), "false_positive_span_count": len(flagged),
                        "evaluation_incomplete": incomplete,
                        "evaluation_error": "Missing span(s) or judge score(s)." if incomplete else None})
    all_healthy_spans = sum(item["span_count"] for item in healthy)
    healthy_fp = sum(item["false_positive_span_count"] for item in healthy)
    predicted_roots = sum(bool(r["predicted_root_step"]) for r in rows)
    correct_roots = sum(bool(r["top1"]) for r in rows)
    root_precision = correct_roots / predicted_roots if predicted_roots else 1.0
    root_recall = correct_roots / len(rows) if rows else 0.0
    root_f1 = 2 * root_precision * root_recall / (root_precision + root_recall) if root_precision + root_recall else 0.0
    return {
        "benchmark": "forensics_live_midflight_v2", "judge_model": judge_model or "pipeline model",
        "judge_mode": judge_mode or "classic",
        "cases": len(rows),
        "healthy_controls": len(healthy), "fault_cases": rows, "healthy_cases": healthy,
        "incomplete_evaluations": sum(bool(r["evaluation_incomplete"]) for r in rows)
        + sum(bool(r["evaluation_incomplete"]) for r in healthy),
        "metrics": {
            "root_top1_accuracy": mean(float(r["top1"]) for r in rows) if rows else 0.0,
            "root_top3_accuracy": mean(float(r["top3"]) for r in rows) if rows else 0.0,
            "root_localization_precision": root_precision,
            "root_localization_recall": root_recall,
            "root_localization_f1": root_f1,
            "rcc_mean_reciprocal_rank": mean(1 / r["rcc_rank"] if r["rcc_rank"] else 0.0 for r in rows) if rows else 0.0,
            "injected_fault_detection_recall": mean(float(r["injected_step_detected"]) for r in rows) if rows else 0.0,
            "healthy_span_false_positive_rate": healthy_fp / all_healthy_spans if all_healthy_spans else 0.0,
            "first_failed_baseline_accuracy": mean(float(r["first_failed_step"] == next((i for i, s in enumerate(r["span_evidence"]) if s["step"] == r["fault_step"]), None)) for r in rows) if rows else 0.0,
            "lowest_score_baseline_accuracy": mean(float(r["lowest_score_step"] == next((i for i, s in enumerate(r["span_evidence"]) if s["step"] == r["fault_step"]), None)) for r in rows) if rows else 0.0,
            "last_failed_baseline_accuracy": mean(float(r["last_failed_step"] == next((i for i, s in enumerate(r["span_evidence"]) if s["step"] == r["fault_step"]), None)) for r in rows) if rows else 0.0,
            "highest_local_severity_baseline_accuracy": mean(float(r["lowest_score_step"] == next((i for i, s in enumerate(r["span_evidence"]) if s["step"] == r["fault_step"]), None)) for r in rows) if rows else 0.0,
            "ps_downstream_judge_degradation_correlation": _correlation(
                [r["ps"] for r in rows], [r["downstream_degradation"] for r in rows]
            ),
        },
        "label_limitations": "Only the injected stage has guaranteed ground truth. Root-localization precision/recall compare predicted root spans to that injected stage. Complete span-level failure precision/recall cannot be measured without human labels for downstream outcomes. Downstream judge-score degradation correlation is observational, not causal proof. Healthy-control FPR is span-based.",
    }


def run_gold_judges(models: list[str], dataset_path=Path("research/data/judge_gold_cases.json")):
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    output = {"benchmark": "curated_judge_gold_v1", "cases": len(dataset["cases"]),
              "label_provenance": dataset["description"], "models": {}}
    for model in models:
        judge = Judge(model=model, review_mode="source")
        rows = []
        for case in dataset["cases"]:
            result = judge.evaluate(case["step"], case["step"], case["output"], case["output"], case["source"])
            rows.append({"case_id": case["id"], "split": case["split"],
                         "expected_pass": case["expected_pass"],
                         "predicted_pass": result.passed, "score": result.overall_score,
                         "criteria": result.criteria_scores, "issues": result.issues,
                         "reasoning": result.reasoning,
                         "correct": result.passed == case["expected_pass"]})
        metrics = {}
        for split in ("train", "test"):
            selected = [row for row, case in zip(rows, dataset["cases"]) if case["split"] == split]
            metrics[split] = {"cases": len(selected), "accuracy": sum(r["correct"] for r in selected) / len(selected) if selected else None}
        output["models"][model] = {"metrics": metrics, "rows": rows}
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("research/results/forensics_benchmark.json"))
    parser.add_argument("--live", action="store_true", help="Run cases against the actual local API")
    parser.add_argument("--limit", type=int, default=12, help="Live fault cases; max 12 for domain × stage coverage")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--judge-model", default=None, help="Use an independent Ollama model as judge")
    parser.add_argument("--judge-mode", choices=("classic", "source"), default=None)
    parser.add_argument("--gold-eval", action="store_true", help="Evaluate curated labeled judge cases")
    parser.add_argument("--models", nargs="+", default=["qwen2.5:1.5b", "qwen2.5:7b-instruct"])
    args = parser.parse_args()
    if args.gold_eval:
        report = run_gold_judges(args.models)
    else:
        report = run_live(args.base_url, args.limit, args.judge_model, args.judge_mode) if args.live else run_deterministic()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if "models" in report:
        summary = {"benchmark": report["benchmark"], "cases": report["cases"],
                   "model_metrics": {name: value["metrics"] for name, value in report["models"].items()}}
    elif "test_metrics" in report:
        summary = {"benchmark": report["benchmark"], "cases": report["cases"],
                   "train_cases": report["train_cases"], "test_cases": report["test_cases"],
                   "test_metrics": report["test_metrics"], "chosen": report["tuning"]["chosen"]}
    else:
        summary = {"benchmark": report["benchmark"], "cases": report["cases"],
                   "healthy_controls": report["healthy_controls"], "metrics": report["metrics"]}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
