"""Four live cases for a reviewer: one clean input and three known stage faults."""

import json
from pathlib import Path

import requests

from research.forensics_benchmark import DOMAINS


def main():
    base = "http://127.0.0.1:8000/api/pipeline/run"
    rows = []
    for stage in (None, "extraction", "classification", "summarization"):
        response = requests.post(base, json={
            "input_text": DOMAINS["financial"],
            "inject_fault": stage is not None,
            "inject_before_downstream": stage is not None,
            "fault_step": stage or "extraction",
            "auto_evaluate": True, "auto_heal": False,
        }, timeout=600)
        response.raise_for_status()
        data = response.json()
        failures = [item["step_name"] for item in data.get("failures", [])]
        predicted = (data.get("root_cause") or {}).get("root_step_name")
        rows.append({
            "case": stage or "clean control", "trace_id": data["trace"]["trace_id"],
            "score": data["trace"].get("final_score"),
            "flagged_steps": failures, "predicted_root": predicted,
            "injected_step_detected": stage in failures if stage else None,
            "root_correct": predicted == stage if stage else predicted is None,
            "span_scores": {span["step_name"]: span.get("judge_score")
                            for span in data["trace"]["spans"]},
        })
        print(f"{stage or 'clean control'}: flagged={failures}, predicted={predicted}", flush=True)
    report = {"description": "Live financial demo. Known injected stages are ground truth only for the three fault cases.",
              "rows": rows}
    path = Path("research/results/review_demo_check.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
