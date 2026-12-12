"""Live, labelled proofreading regression check. Run explicitly with --live."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from research.edit_metrics import assess
from src.feedback.proofreading import proofread
from src.llm.provider import get_llm_provider


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--provider", choices=("ollama", "gemini"), default="ollama")
    parser.add_argument("--short", action="store_true", help="Use four errors and four clean controls for a quick demo comparison")
    args = parser.parse_args()
    if not args.live:
        parser.error("Use --live to call the selected model")
    llm = get_llm_provider(provider_type=args.provider, **({"model":"qwen2.5:7b-instruct"} if args.provider=="ollama" else {}))
    if not llm.is_available():
        parser.error("Set GEMINI_API_KEY." if args.provider == "gemini" else "Start Ollama before running the benchmark.")
    cases = json.loads(Path("data/datasets/writing_regression_cases.json").read_text(encoding="utf-8"))
    if args.short:
        cases = [case for case in cases if not case.get("control")][:4] + [case for case in cases if case.get("control")]
    source = "\n\n".join(case["input"] for case in cases)
    started = perf_counter()
    result = proofread(source, llm)
    passages = result["corrected_text"].split("\n\n")
    if len(passages) != len(cases):
        raise ValueError("Cannot align corrected paragraphs with labelled cases")
    checks = [{**case, **assess(case, passage)} for case, passage in zip(cases, passages)]
    report = {"provider": args.provider, "model": llm.model,
              "elapsed_seconds": round(perf_counter() - started, 2), "reference_checks": len(checks),
              "reference_checks_passed": sum(item["exact"] for item in checks),
              "clean_controls": sum(item.get("control", False) for item in checks),
              "clean_controls_preserved": sum(item["exact"] for item in checks if item.get("control")),
              "missed_edits": sum(i["missed"] for i in checks),
              "off_reference_edits": sum(i["off_reference"] for i in checks),
              "cases": checks, "result": result}
    directory = Path("research/results")
    directory.mkdir(parents=True, exist_ok=True)
    suffix = "_short" if args.short else ""
    provider_suffix = "_gemini" if args.provider == "gemini" else ""
    (directory / f"writing_exact_benchmark{provider_suffix}{suffix}.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key not in {"cases", "result"}}, indent=2))
    print("Quality status:", result["status"])
    print("Remaining issues:", len(result["remaining_issues"]))
    if result["errors"]:
        print("First error:", result["errors"][0]["error"])


if __name__ == "__main__":
    main()
