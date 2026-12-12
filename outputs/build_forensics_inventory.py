"""Build an auditable workbook from repository test and benchmark artifacts."""
from collections import Counter
from pathlib import Path
import json

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "failure_forensics_workflow_and_tests.xlsx"
RESULTS = ROOT / "research" / "results"
LIVE_NAME = "forensics_live_source_audit_qwen15_final.json"
LIVE = json.loads((RESULTS / LIVE_NAME).read_text(encoding="utf-8"))
DEMO = json.loads((RESULTS / "review_demo_check.json").read_text(encoding="utf-8"))

test_lines = (ROOT / "outputs" / "pytest_collected.txt").read_text(encoding="utf-8-sig").splitlines()
test_counts = Counter(line.split("::")[0] for line in test_lines if line.startswith("tests/") and "::" in line)
assert sum(test_counts.values()) == 254

wb = Workbook()
wb.remove(wb.active)
navy, blue, pale, gray, green, amber = "233B50", "336B87", "EAF2F6", "F3F6F7", "16674E", "FFF1D5"


def sheet(name, title, headers, rows, widths, note=None):
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    ws["A2"] = title
    ws["A2"].font = Font(name="Aptos", size=15, bold=True, color=navy)
    ws["A3"] = name
    ws["A3"].font = Font(name="Aptos", size=9, color=blue)
    start = 7 if note else 6
    if note:
        ws["A5"] = note
        ws["A5"].alignment = Alignment(wrap_text=True, vertical="center")
        ws["A5"].font = Font(name="Aptos", size=10, color=navy)
        ws.row_dimensions[5].height = 36
    for i, h in enumerate(headers, 1):
        c = ws.cell(start, i, h)
        c.fill = PatternFill("solid", fgColor=navy)
        c.font = Font(name="Aptos", size=10, bold=True, color="FFFFFF")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[start].height = 30
    for ri, row in enumerate(rows, start + 1):
        for ci, value in enumerate(row, 1):
            c = ws.cell(ri, ci, value)
            c.font = Font(name="Aptos", size=10, color="202B32")
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if ri % 2 == 0:
                c.fill = PatternFill("solid", fgColor=gray)
        ws.row_dimensions[ri].height = 44 if name in {"Workflow", "Formulae", "Scenarios"} else 30
    for i, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = f"B{start + 1}"
    ws.auto_filter.ref = f"A{start}:{get_column_letter(len(headers))}{max(start, start + len(rows))}"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    return ws


overview = [
    ("Repository tests", 254, "Passed on 12 Dec 2026 with .venv Python: pytest tests -q -p no:cacheprovider", "Current test run"),
    ("Test files", len(test_counts), "Each pytest file is listed on Test files tab", "Current test run"),
    ("Saved live fault cases", len(LIVE["fault_cases"]), "4 domains x 3 injected stages; one saved run per combination", LIVE_NAME),
    ("Injected root at rank 1", sum(bool(r["top1"]) for r in LIVE["fault_cases"]), "12 of 12 in this specific saved run", LIVE_NAME),
    ("Injected fault detected", sum(bool(r["injected_step_detected"]) for r in LIVE["fault_cases"]), "12 of 12 in this specific saved run", LIVE_NAME),
    ("Saved live clean controls", len(LIVE["healthy_cases"]), "One control per domain; one clinical control had a flagged classification span", LIVE_NAME),
    ("Financial demo cases", len(DEMO["rows"]), "1 clean + 3 injected; separate saved run, conceptually overlaps live benchmark", "review_demo_check.json"),
    ("Synthetic calibration cases", 48, "36 training and 12 holdout cases; generated scores, no live LLM calls", "forensics_benchmark.json"),
    ("Deterministic root cases", 24, "8 per injected stage; synthetic span scores", "root_cause_benchmark.json"),
    ("Curated judge cases", 12, "8 train, 4 test; small gold set, not a broad independent evaluation", "judge_gold_comparison.json"),
]
sheet("Overview", "Workflow and test evidence", ["Measure", "Count", "Meaning", "Evidence"], overview,
      [30, 13, 85, 48], "Counts from different saved reports may reuse the same scenario designs. Do not add them to claim unique document coverage. Passing tests do not establish real-world diagnosis accuracy.")

workflow = [
    (1, "Input", "Paste text or upload TXT, JSON, MD, CSV, PDF, DOCX. Browser calls /api/documents/parse for files.", "Text extracted; file or extraction error reported", "server.py; src/pipeline/documents.py; static/app.js"),
    (2, "Route by length", "Up to 4,000 characters: /api/pipeline/run. Longer: /api/pipeline/run-document, split into parts up to 3,200 characters (max 250,000 characters).", "Each part processed separately; coverage reported", "static/app.js; server.py; src/pipeline/long_document.py"),
    (3, "Structure", "Normalize whitespace and infer clinical, financial, security, customer support or general domain.", "Title, domain, counts, source text", "src/pipeline/smart_input.py"),
    (4, "Execute", "Intake -> Extraction -> Classification -> Summarization; later steps receive prior outputs.", "A trace and four ordered spans with inputs, outputs, prompts, latency and errors", "server.py; src/pipeline/base.py; src/tracing"),
    (5, "Judge", "Intake gets 1.0 if no error. LLM judges extraction, classification and summarization using stage criteria and source context.", "Per-span score, criteria, reasoning and issues; outage recorded separately", "src/evaluation/evaluator.py; src/evaluation/judge.py"),
    (6, "Source audit", "Check factual fields against source sentences, numeric tokens and selected contradiction patterns.", "Explicit conflicts cap a step score at 0.40; unsupported overlap alone is metadata", "src/evaluation/grounding.py; src/evaluation/evaluator.py"),
    (7, "Detect and classify", "Judge score below 0.70 becomes a failure; judge outage becomes LLM_ERROR. Classifier assigns a failure type.", "Failure list with severity, evidence and type", "src/failure/detector.py; src/failure/classifier.py"),
    (8, "Propagation", "For each detected failure, compare downstream scores to the 0.80 baseline and calculate PS.", "Downstream path scores and aggregate propagation score", "src/failure/propagation.py"),
    (9, "Root cause", "Rank all failing spans using RCC plus downstream lexical evidence.", "Predicted root span and ranked candidates", "src/failure/root_cause.py"),
    (10, "Repair attempt", "Map failure types to prompt/parameter recommendations; rerun adapted pipeline when enabled.", "Candidate trace and baseline/adapted scores", "src/feedback/adaptive_optimizer.py; server.py"),
    (11, "Repair gate", "Accept candidate only if its overall score improves and every stage has score >=0.70 and no error.", "Accepted or rejected repair with reason", "server.py"),
    (12, "Render result", "Build a source-backed brief from verified extraction claims; if unavailable, preserve original source for review.", "Client document plus citations or review status; developer trace remains available", "src/presentation/document_renderer.py; static/app.js"),
    (13, "Long document merge", "Combine verified part documents and source offsets; identify failed parts.", "Combined brief or partial result; no cross-part contradiction check", "src/pipeline/long_document.py"),
    (14, "Storage/export", "Persist traces, spans and failures to SQLite. Markdown forensic report is available from API. Proofreading mode has separate PDF/DOCX exporters.", "Saved trace and report; pipeline forensics itself has no direct PDF export in current browser flow", "server.py; src/storage; static/app.js"),
]
sheet("Workflow", "From input to output", ["Order", "Process", "Exact action", "Check or output", "Code"], workflow,
      [9, 23, 93, 65, 57])

domains = {"clinical": "family history attributed to patient; negation preserved",
           "financial": "revenue increase vs GAAP net loss; quantities/periods preserved",
           "security": "scanner noise vs IAM escalation; containment vs exfiltration status",
           "general": "enterprise announcement; factual claims stay source supported"}
live_by = {(r["domain"], r["fault_step"]): r for r in LIVE["fault_cases"]}
clean_by = {r["domain"]: r for r in LIVE["healthy_cases"]}
scenario_rows = []
for domain, expected in domains.items():
    for fault in ("clean", "extraction", "classification", "summarization"):
        if fault == "clean":
            r = clean_by[domain]
            outcome = "No flag" if not r.get("flagged_steps") else "Flagged: " + ", ".join(r["flagged_steps"])
            correct = not bool(r.get("flagged_steps"))
            purpose = "False alarm check on a normal run"
        else:
            r = live_by[(domain, fault)]
            outcome = f"Root: {r.get('predicted_root_step')}; detected: {r.get('injected_step_detected')}"
            correct = bool(r["top1"])
            purpose = f"Plant known fault at {fault}; check detection and rank 1 root"
        scenario_rows.append((domain, fault, purpose, expected, 1, "Yes" if correct else "No", outcome, LIVE_NAME))
edge_cases = [
    ("Input", "empty text", "Reject with 400", "No trace created", "tests/test_api.py"),
    ("Input", "DOCX parse", "Extract paragraphs/tables", "Formatting is not fully preserved in pipeline input", "tests/test_documents.py"),
    ("Input", "PDF parse", "Extract selectable text", "Scanned image PDFs need OCR; no OCR here", "tests/test_documents.py"),
    ("Input", "long document", "Chunk, run each part, merge", "Missing part makes overall document partial", "tests/test_long_document.py"),
    ("Judge", "provider or JSON error", "Keep score unset and flag evaluation unavailable", "Do not treat outage as semantic zero", "tests/test_evaluation.py"),
    ("Grounding", "unsupported number", "Flag numeric conflict", "Score cap to 0.40 in evaluation", "tests/test_grounding.py"),
    ("Grounding", "wrong attribution or negation", "Flag contradiction", "Score cap to 0.40", "tests/test_grounding.py"),
    ("Detection", "score = 0.70", "No threshold failure", "Below 0.70 only", "tests/test_failure.py"),
    ("Detection", "score < 0.70", "Create failure", "Severity = 1 - score", "tests/test_failure.py"),
    ("Propagation", "downstream score below baseline", "Calculate degradation and PS", "This is heuristic score evidence", "tests/test_propagation.py"),
    ("Root cause", "multiple failed spans", "Rank all candidates", "May choose wrong root in live data", "tests/test_root_cause.py"),
    ("Repair", "candidate accepted", "Rerun and pass acceptance gate", "Improved score and all stages pass", "tests/test_feedback.py"),
    ("Repair", "candidate rejected", "Preserve original source for review", "Do not show failed repair as verified", "tests/test_document_renderer.py"),
    ("Storage", "persist/reload trace", "Save and retrieve SQLite records", "Trace/span linkage retained", "tests/test_storage.py"),
    ("Export", "forensic Markdown report", "GET /api/report/{trace_id}", "No direct forensic PDF export in browser", "server.py"),
    ("Boundary", "OCR scanned PDF", "Not supported", "Requires separate OCR implementation/test", "Not tested"),
    ("Boundary", "cross-part contradiction", "Not checked across chunks", "Needs corpus-level audit", "Not tested"),
    ("Boundary", "arbitrary unseen documents", "No finite exhaustive set", "Requires labelled external test set", "Not tested"),
]
for area, name, action, expected, evidence in edge_cases:
    scenario_rows.append((area, name, action, expected, 0, "See test file" if evidence.startswith("tests/") else "Not tested", "No per-scenario count claimed", evidence))
sheet("Scenarios", "Scenario matrix and coverage", ["Domain or area", "Scenario", "Test definition", "Expected result", "Saved live runs", "Result", "Observed detail", "Evidence"], scenario_rows,
      [19, 20, 62, 69, 15, 19, 56, 47], "The 16 core combinations are a bounded scenario matrix, not every possible input. A test file count does not identify how many tests exercise one edge case.")

live_rows = []
for r in LIVE["fault_cases"]:
    live_rows.append((LIVE_NAME, r["case_id"], "Live injected", r["domain"], r["fault_step"], r.get("predicted_root_step") or "", "Yes" if r["injected_step_detected"] else "No", "Yes" if r["top1"] else "No", r.get("ps"), r.get("rcc"), ", ".join(r.get("unattributed_flagged_steps", []))))
for i, r in enumerate(LIVE["healthy_cases"], 1):
    live_rows.append((LIVE_NAME, f"control-{i:02}", "Live clean", r["domain"], "none", "", "", "Yes" if not r.get("flagged_steps") else "No", "", "", ", ".join(r.get("flagged_steps", []))))
for r in DEMO["rows"]:
    live_rows.append(("review_demo_check.json", str(r["case"]), "Separate live demo", "financial", "none" if r["case"] == "clean control" else r["case"], r.get("predicted_root") or "", "" if r["injected_step_detected"] is None else str(r["injected_step_detected"]), str(r["root_correct"]), "", "", ", ".join(r.get("flagged_steps", []))))
sheet("Live results", "Saved live case outcomes", ["Saved report", "Case ID", "Run type", "Domain", "Known injected stage", "Predicted root", "Injected stage found", "Root or clean correct", "PS", "RCC", "Other flagged steps"], live_rows,
      [49, 18, 21, 15, 20, 17, 20, 21, 11, 11, 31], "The final source-audit report is one saved 16-run benchmark. The four financial demo cases are a separate run and should not be counted as new domain-stage combinations.")

test_rows = []
test_scenarios = {
    "api": "Request validation and API responses",
    "document renderer": "Source-backed final brief and original-source fallback",
    "documents": "PDF, DOCX and text ingestion and limits",
    "docx editor": "Word file editing and layout preservation",
    "evaluation": "Judge scores, errors and overall trace scoring",
    "failure": "Threshold detection and failure classification",
    "feedback": "Adaptive recommendations and regression comparison",
    "forensics benchmark": "Synthetic calibration metrics and split",
    "gemini proofreading": "Gemini writing provider behavior",
    "grounding": "Claim matching and source contradiction guards",
    "integration e2e": "End-to-end pipeline integration with test doubles",
    "llm integration": "LLM client/provider request and response handling",
    "long document": "Chunk boundaries and part aggregation",
    "models": "Pydantic model validation",
    "models integration": "Cross-model serialization and validation",
    "pipeline": "Four-stage pipeline execution and data passing",
    "proofreading": "Proofreading API and document result",
    "propagation": "PS calculation and downstream paths",
    "root cause": "RCC candidate calculation and ranking",
    "root cause benchmark": "Deterministic known-root case comparison",
    "smart input and providers": "Domain detection, input structure and provider selection",
    "storage": "SQLite save, retrieve and delete",
    "tracing": "Trace and span capture",
    "writing pipeline": "Writing repair, checks and preservation",
}
for path, count in sorted(test_counts.items()):
    label = path.removeprefix("tests/test_").removesuffix(".py").replace("_", " ")
    test_rows.append((label, test_scenarios[label], count, path, "Passed in current full pytest run"))
sheet("Test files", "Repository test counts by scenario group", ["Area", "Testing scenario", "Number of tests", "Test file", "Run result"], test_rows,
      [29, 68, 19, 43, 43], "Counts are collected pytest cases. They include mocked and deterministic tests; they are not 254 independent live LLM evaluations.")

study_rows = []
study_specs = [
    ("root_cause_benchmark.json", "Synthetic root", "24 known-root synthetic traces", "Deterministic score patterns; no live model"),
    ("forensics_benchmark.json", "Synthetic calibration", "48 generated cases, 36 train and 12 holdout", "Generated scores; no live model"),
    ("forensics_source_judge_calibration.json", "Synthetic calibration", "48 generated cases, 36 train and 12 holdout", "Alternative judge parameter study"),
    ("forensics_live_v2.json", "Live forensics", "12 injected + 4 clean", "Earlier model/judge configuration"),
    ("forensics_live_source_judge.json", "Live forensics", "12 injected + 4 clean", "Source-aware judge experiment"),
    ("forensics_live_qwen7b_source.json", "Live forensics", "12 injected + 4 clean", "Qwen 7B judge experiment"),
    ("forensics_live_source_audit_qwen15.json", "Live forensics", "12 injected + 4 clean", "Intermediate source-audit run"),
    ("forensics_live_source_audit_qwen15_final.json", "Live forensics", "12 injected + 4 clean", "Final saved source-audit run; 12/12 top-1, 1/16 clean span flags"),
    ("forensics_source_audit_recheck.json", "Live recheck", "12 injected + 4 clean", "Recheck of source-audit setup"),
    ("judge_gold_comparison.json", "Curated judge", "12 labeled examples", "8 training, 4 test; small set"),
    ("review_demo_check.json", "Live demo", "1 financial clean + 3 injected", "Separate demo; all 4 expected results in saved run"),
    ("writing_benchmark.json", "Writing (secondary)", "20 cases", "Separate proofreading path"),
    ("writing_benchmark_short.json", "Writing (secondary)", "8 cases", "Separate proofreading path"),
    ("writing_exact_benchmark.json", "Writing (secondary)", "20 cases", "Separate proofreading path"),
    ("writing_full_sample.json", "Writing (secondary)", "1 long sample", "Separate proofreading path"),
    ("writing_repeat_controlled.json", "Writing (secondary)", "1 controlled repeat", "Separate proofreading path"),
    ("writing_repeat_dfs.json", "Writing (secondary)", "1 DFS repeat", "Separate proofreading path"),
    ("fault_study.jsonl", "Raw study data", "48 JSONL rows", "Rows are raw records, not additional unique live tests"),
    ("pipeline_faults.jsonl", "Raw study data", "6 JSONL rows", "Rows are raw records, not additional unique live tests"),
]
for file, kind, population, limit in study_specs:
    study_rows.append((file, kind, population, limit))
sheet("Saved studies", "Saved benchmark and study inventory", ["File", "Study type", "Recorded cases", "Interpretation"], study_rows,
      [54, 25, 39, 77], "Reports are historical snapshots from different code/model configurations. Their populations overlap. Only the 254-test suite was rerun while preparing this workbook.")

formulas = [
    ("Failure threshold", "score < 0.70", "A scored span below threshold is flagged", "src/failure/detector.py", "Current"),
    ("Local severity", "S_L = 1 - judge_score", "Failure severity and RCC input", "src/failure/detector.py; src/failure/root_cause.py", "Current and original"),
    ("Trace score", "mean(scored non-intake spans), rounded to 2 decimals", "Overall pipeline score; normally 3 LLM stages", "src/evaluation/evaluator.py", "Current"),
    ("Original PS", "drop=max(0, source_score-target_score); if both <0.70 and drop=0, drop=(1-target)*(1-source); PS=min(1,drop/(1+0.1*distance)); aggregate=mean(positive paths)", "This was the early formula you supplied; it is not the current production calculation", "Original project specification supplied in chat", "Historical proposal"),
    ("Current PS", "D_i=max(0, B_i-score_i); B_i default 0.80; PF=1+0.1*(N-1); C_J=mean(downstream span.confidence); PS=min(1, sum(D_i)*PF*C_J)", "Downstream degradation for each detected failure; N=number of downstream spans", "src/failure/propagation.py", "Current"),
    ("Current path impact", "P_I=max(min(1,D_i*C_J)) over downstream paths", "RCC downstream impact. No step-distance decay is applied", "src/failure/propagation.py; src/failure/root_cause.py", "Current"),
    ("Original RCC", "RCC=min(1, 0.6*S_L + 0.4*max(PS outgoing))", "Early two-signal root confidence supplied in chat; not current production calculation", "Original project specification supplied in chat", "Historical proposal"),
    ("Current RCC", "RCC=clip(0.3*S_L + 0.4*P_I + 0.2*C_J + 0.1*E_S, 0, 1)", "For each failing span; E_S is source/output/trace evidence availability", "src/failure/root_cause.py", "Current"),
    ("Current rank", "rank=0.9*RCC + 0.1*downstream_evidence", "Top ranked failing span is selected as predicted root", "src/failure/root_cause.py", "Current"),
    ("Repair gate", "adapted_score > baseline_score AND all spans score >= 0.70 AND no span error", "Only then adapted trace becomes final candidate", "server.py", "Current"),
    ("Source audit cap", "if explicit conflict, score=min(judge_score,0.40)", "Numeric/negation/status/attribution and selected other conflict patterns", "src/evaluation/evaluator.py; src/evaluation/grounding.py", "Current"),
]
sheet("Formulae", "Scoring formulae and where used", ["Metric", "Exact rule", "Use and interpretation", "Code or source", "Version"], formulas,
      [23, 92, 71, 61, 20], "PS, RCC and rank are heuristics. A high score is not proof that the document is factually correct or that the predicted root is causal.")

OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
check = load_workbook(OUT, read_only=True, data_only=True)
assert check.sheetnames == ["Overview", "Workflow", "Scenarios", "Live results", "Test files", "Saved studies", "Formulae"]
assert check["Live results"].max_row - 7 == 20
assert sum(check["Test files"].cell(r, 3).value for r in range(8, check["Test files"].max_row + 1)) == 254
print(OUT)
