from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable

OUT = Path('output/pdf/FailureForensicsTool_Project_Review_Guide.pdf')
OUT.parent.mkdir(parents=True, exist_ok=True)
W, H = A4
GREEN = colors.HexColor('#126b50')
DARK = colors.HexColor('#17231f')
MUTED = colors.HexColor('#52635d')
LIGHT = colors.HexColor('#edf5f1')
LINE = colors.HexColor('#cbd9d2')
AMBER = colors.HexColor('#fff4d7')

s = getSampleStyleSheet()
s.add(ParagraphStyle(name='Cover', parent=s['Title'], fontName='Helvetica-Bold', fontSize=27, leading=32, textColor=DARK, alignment=1, spaceAfter=12))
s.add(ParagraphStyle(name='CoverSub', parent=s['Normal'], fontSize=13, leading=19, textColor=MUTED, alignment=1, spaceAfter=18))
s.add(ParagraphStyle(name='H1x', parent=s['Heading1'], fontName='Helvetica-Bold', fontSize=18, leading=23, textColor=GREEN, spaceBefore=9, spaceAfter=8, keepWithNext=True))
s.add(ParagraphStyle(name='H2x', parent=s['Heading2'], fontName='Helvetica-Bold', fontSize=12.5, leading=16, textColor=DARK, spaceBefore=8, spaceAfter=5, keepWithNext=True))
s.add(ParagraphStyle(name='Bodyx', parent=s['BodyText'], fontSize=9.1, leading=13.2, textColor=DARK, spaceAfter=6))
s.add(ParagraphStyle(name='Smallx', parent=s['BodyText'], fontSize=7.7, leading=10, textColor=DARK, spaceAfter=2))
s.add(ParagraphStyle(name='Bulletx', parent=s['BodyText'], fontSize=9, leading=12.7, leftIndent=12, firstLineIndent=-7, bulletIndent=2, textColor=DARK, spaceAfter=3))
s.add(ParagraphStyle(name='Codex', parent=s['Code'], fontName='Courier', fontSize=7.8, leading=10.2, textColor=DARK, backColor=LIGHT, borderColor=LINE, borderWidth=.5, borderPadding=7, spaceBefore=4, spaceAfter=7))
s.add(ParagraphStyle(name='Callout', parent=s['BodyText'], fontName='Helvetica-Bold', fontSize=9, leading=13, textColor=DARK, backColor=AMBER, borderColor=colors.HexColor('#e1b647'), borderWidth=.7, borderPadding=7, spaceBefore=5, spaceAfter=8))

def P(x, style='Bodyx'):
    return Paragraph(x, s[style])

def bullets(items):
    return [P('&#8226; ' + x, 'Bulletx') for x in items]

def T(rows, widths, header=True):
    t = Table([[P(str(c), 'Smallx') for c in row] for row in rows], colWidths=widths, repeatRows=1 if header else 0, hAlign='LEFT')
    cmd = [('GRID',(0,0),(-1,-1),.35,LINE),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]
    if header: cmd += [('BACKGROUND',(0,0),(-1,0),GREEN),('TEXTCOLOR',(0,0),(-1,0),colors.white)]
    for i in range(1 if header else 0, len(rows)):
        if i % 2 == (1 if header else 0): cmd.append(('BACKGROUND',(0,i),(-1,i),colors.HexColor('#f7faf8')))
    t.setStyle(TableStyle(cmd))
    return t

def hf(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE); canvas.setLineWidth(.5)
    canvas.line(18*mm,H-14*mm,W-18*mm,H-14*mm)
    canvas.setFont('Helvetica-Bold',8); canvas.setFillColor(GREEN); canvas.drawString(18*mm,H-10.5*mm,'FAILUREFORENSICSTOOL')
    canvas.setFont('Helvetica',7.5); canvas.setFillColor(MUTED); canvas.drawRightString(W-18*mm,H-10.5*mm,'Project Review Guide | December 2026')
    canvas.line(18*mm,14*mm,W-18*mm,14*mm); canvas.drawString(18*mm,9*mm,'Semantic pipeline failure diagnosis and guarded document repair'); canvas.drawRightString(W-18*mm,9*mm,f'Page {doc.page}')
    canvas.restoreState()

doc = BaseDocTemplate(str(OUT), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=18*mm, bottomMargin=18*mm, title='FailureForensicsTool Project Review Guide', author='FailureForensicsTool team')
doc.addPageTemplates([PageTemplate(id='all', frames=Frame(18*mm,20*mm,W-36*mm,H-40*mm,id='normal',topPadding=4*mm,bottomPadding=4*mm), onPage=hf)])
S = []

S += [Spacer(1,28*mm),P('FailureForensicsTool','Cover'),P('Project Review Guide','CoverSub'),HRFlowable(width='55%',thickness=2,color=GREEN,hAlign='CENTER'),Spacer(1,15*mm),P('Semantic failure diagnosis, propagation analysis, root-cause ranking, and guarded document repair for multi-step language-model pipelines.','CoverSub'),Spacer(1,12*mm)]
S += [T([['Project team','Nayan Nagendra, Khushal Nagpure, Om Agarwal, Rajnee Padwal'],['Department','Computer Engineering'],['Institute','Vishwakarma Institute of Technology, Pune'],['Primary stack','Python, FastAPI, Uvicorn, SQLite, Vanilla JavaScript, Ollama, Gemini API'],['Review date','December 2026']], [38*mm,125*mm], False),Spacer(1,18*mm),P('This guide is written for the final demonstration and viva. It describes the implemented behavior, measured checks available in the repository, and limits that should be stated honestly.','Callout'),PageBreak()]

S += [P('1. Executive Summary','H1x'),P('FailureForensicsTool observes semantic failures inside multi-step LLM workflows. A pipeline can return HTTP 200 and still be wrong because an upstream extraction, classification, or synthesis silently changed the meaning of the source. Traditional infrastructure tracing records latency and status. This project adds semantic evidence at each pipeline span, then uses that evidence to identify likely failure origins and test a safer repair.')]
S += [P('The project has two related workflows.','H2x')]+bullets(['The core forensic workflow runs Intake -> Extraction -> Classification -> Summarization, scores each stage, detects failures, measures downstream propagation, ranks root-cause candidates, and can apply an adaptive prompt repair.','The writing workflow accepts text, PDF, or DOCX content, applies bounded language correction and review, protects technical content, records every part as a trace, and exports corrected text or a PDF. DOCX input can retain its original Word structure for Word/PDF export.'])
S += [P('The central design decision is inspectability. A client sees the corrected result and a concise explanation. A developer can open the trace to see prompts, raw responses, scores, rejected edits, repairs, failures, propagation paths, and root-cause candidates.','Callout')]

S += [P('2. Problem Statement and Motivation','H1x'),P('LLM pipeline failures are often semantic rather than operational. A model may invent an entity, assign the wrong category, omit an important fact, or produce an incomplete summary while the software continues normally. When downstream stages trust the intermediate output, the final answer can remain fluent and appear credible.')]
S += [T([['Question','What the system answers'],['Where did the meaning change?','Span-level inputs, outputs, prompts, latency, and judge scores'],['How serious was the local failure?','Severity = 1 - semantic score'],['Did the error affect later stages?','Propagation Score with step-distance decay'],['Which failed stage is the likely origin?','Root Cause Confidence ranking'],['Can a repair be trusted?','Adaptive repair followed by regression comparison or writing quality gates']], [54*mm,109*mm])]

S += [P('3. Architecture','H1x'),P('The architecture is a local web application with optional cloud inference. FastAPI is the integration layer. Pipeline steps call a provider abstraction, evaluations attach scores to spans, forensic engines analyze the trace, and repositories persist results in SQLite.')]
S += [T([['Client','API and orchestration','LLM providers','Forensics and storage'],['Vanilla HTML/CSS/JS SPA\nClient view and Developer tools\nOptional Streamlit UI','FastAPI + Uvicorn\nPipeline, upload, history, export routes','Ollama / Qwen 2.5\nGemini Developer API\nGroq-compatible provider','Trace and Span models\nJudge, FailureDetector\nPropagationAnalyzer, RootCauseEngine\nSQLite repositories']], [39*mm]*4)]
S += [P('Data flow','H2x'),P('User input -> validation and normalization -> pipeline execution -> span capture -> semantic evaluation -> failure detection -> propagation and root-cause analysis -> optional adaptive repair -> regression or quality gate -> client result and developer telemetry.')]
S += [P('The project does not use Docker. It runs directly from Python with Uvicorn. Ollama runs as a separate local service on port 11434 when local inference is selected.','Callout'),PageBreak()]

S += [P('4. Core Pipeline Workflow','H1x'),P('The demonstration pipeline is sequential. Each stage receives the previous stage output and produces a structured result. The trace preserves the sequence so a later low score can be compared with earlier scores.')]
S += [T([['Step','Purpose','Typical output'],['Intake','Normalize input and identify usable document text','Clean text and metadata'],['Extraction','Find entities, facts, relationships, and assertions','Structured facts with confidence'],['Classification','Assign type, category, sentiment, relevance, and confidence','Labels and scores'],['Summarization','Synthesize findings and actions','Executive summary, conclusions, action items']], [27*mm,68*mm,68*mm])]
S += [P('Input handling','H2x')]+bullets(['Flexible keys include document, text, raw_text, input, and content.','Smart input detects clinical, financial, security, customer support, and general domains.','Four presets cover clinical distraction, financial discrepancy, cloud-security context noise, and a clean enterprise announcement.','Deterministic fallbacks represent model-generation failures without crashing the whole request.'])
S += [P('Semantic evaluation','H2x'),P('The evaluator skips model judging for a successful deterministic Intake span and assigns it 1.0. Other stages use structured judge responses containing an overall score, criteria scores, pass status, issues, reasoning, and model information. Provider outages remain evaluation errors and are not silently converted into a semantic score of zero.')]

S += [P('5. Trace and Data Model','H1x'),P('A Trace contains trace_id, created_at, status, final_score, total latency, pipeline name, metadata, and ordered spans. A Span contains span_id, trace_id, step name, step index, input data, output data, prompt, raw response, confidence, judge score, latency, status, and error information.')]
S += [T([['SQLite table','Purpose'],['traces','Top-level execution identity and aggregate status'],['spans','Per-step semantic and execution evidence'],['failures','Detected failure type, severity, description, and evidence'],['propagation','Source span, target span, score, and evidence'],['root_causes','Ranked root span, confidence, reasoning, and evidence'],['evaluation_cases','Stored input, failing step, incorrect and corrected output'],['regression_runs','Baseline or adapted result and score']], [40*mm,123*mm])]
S += [P('Persistence is embedded SQLite in data/failure_forensics.db. Trace and case data can also be archived as JSON. API history reconstructs writing review records from persisted child-part traces and the document trace.')]

S += [P('6. Forensic Metrics','H1x'),P('The metrics are explicit heuristics. They make a diagnosis explainable and reproducible. They are not statistically calibrated probabilities.')]
S += [P('Failure threshold','H2x'),P('The default threshold is tau = 0.70. A span with judge_score < 0.70 is flagged. Severity is:'),P('severity(u) = 1.0 - judge_score(u)','Codex')]
S += [P('Propagation Score','H2x'),P('For source span u and downstream span v, v > u:'),P('score_drop = max(0, source_score - target_score)\nif score_drop = 0 and both scores are below 0.70, fallback = (1 - target_score) * (1 - source_score)\ndistance = target.step_index - source.step_index\ndistance_factor = 1 / (1 + distance * 0.1)\nPS(u,v) = clamp(score_drop * distance_factor, 0, 1)','Codex'),P('Trace-level propagation is the arithmetic mean of positive path scores. The distance term makes a nearby downstream change count more strongly than a distant one.')]
S += [P('Root Cause Confidence','H2x'),P('For each failing span:'),P('local_severity = 1 - judge_score\ndownstream_impact = maximum PS from this span to a downstream span\nRCC(u) = clamp(0.6 * local_severity + 0.4 * downstream_impact, 0, 1)','Codex'),P('Candidates are sorted by RCC. The highest-ranked candidate becomes the diagnosed root step. RCC is a ranking signal and needs ground-truth evaluation before stronger causal claims.')]

S += [P('7. Closed-Loop Self-Healing','H1x'),P('AdaptiveOptimizer maps failure categories to prompt constraints and decoding overrides. The target step is wrapped with the recommendation, then RegressionRunner compares baseline and adapted behavior on stored cases.')]
S += [T([['Failure type','Repair'],['Extraction hallucination','Grounding constraint, lower temperature, stricter sampling'],['Misclassification','Disambiguation guideline and conservative decoding'],['Incomplete output','Completeness mandate and minimum-length factor'],['Timeout','Latency constraint, fast tier, bounded token budget'],['Propagation error','Input re-validation and strict validation']], [47*mm,116*mm])]
S += [P('The regression report includes baseline and adapted pass rates, average scores, score gain, fixed cases, introduced regressions, and per-case deltas. An adaptation is accepted only when the average score improves and no previously passing case regresses.')]

S += [P('8. Proofreading and Document Workflow','H1x'),P('The writing workflow is designed for normal paragraphs and moderate documents. It is deliberately separate from full IEEE layout reconstruction.')]
S += [T([['Stage','Behavior'],['Input','Paste text or upload PDF, DOCX, TXT, Markdown, CSV, or JSON'],['Chunking','Extracted prose is processed in bounded parts of about 1,400 characters'],['Correction','Model proposes corrected text and source-position edits'],['Review','Reviewer checks candidate text and returns score plus anchored issues'],['Repair','Up to two targeted repairs are accepted only when score does not fall and issues do not increase'],['Protection','Numbers, units, citations, URLs, technical expressions, negation, and modal qualifications are guarded'],['Output','Corrected text preview, change list, trace, optional typeset PDF, and DOCX/PDF export']], [32*mm,131*mm])]
S += [P('A completed status means no known issue was found by the bounded checks. A needs_review or partial status is shown when a review finds remaining issues or a model call fails. Scientific correctness and source-fact validation are outside the proofreading scope.','Callout')]

S += [P('9. LLM Providers and Runtime','H1x'),P('The provider abstraction supports interchangeable generation and JSON generation. The writing screen lets the user choose local Qwen or cloud Gemini.')]
S += [T([['Provider','Model','Use'],['Ollama','qwen2.5:7b-instruct; qwen2.5:1.5b','Local, private, offline fallback'],['Gemini Developer API','gemini-3.5-flash-lite','Cloud proofreading and review when API key and network are available'],['Groq provider','Configured OpenAI-compatible hosted models','Available abstraction for future provider choice']], [39*mm,54*mm,70*mm])]
S += [P('The local environment includes Python 3.14.6, Pydantic v2, an RTX 4050 Laptop GPU with 6 GB VRAM, and Ollama on port 11434. The demonstrated web application runs on port 8001. Gemini requires GEMINI_API_KEY in .env and sends document text to Google. ChatGPT Plus or Google AI Plus subscriptions do not automatically provide Developer API usage for this application.')]

S += [P('10. API and User Interface','H1x'),P('Client-facing routes','H2x'),T([['Route','Purpose'],['GET /api/status','Local model and Gemini configuration status'],['GET /api/presets','Four built-in scenario templates'],['POST /api/pipeline/run','Execute forensic pipeline with optional controlled fault'],['POST /api/documents/parse','Extract text from uploaded document'],['POST /api/documents/proofread','Proofread pasted or extracted text'],['POST /api/documents/proofread-docx','Proofread DOCX while retaining original package'],['POST /api/documents/proofread-pdf','Export typeset corrected text as PDF'],['POST /api/documents/export-docx-pdf','Convert corrected DOCX to PDF on Windows Word']], [55*mm,108*mm]),Spacer(1,6),P('Developer and history routes','H2x'),T([['Route','Purpose'],['GET /api/traces and /api/traces/{id}','Trace ledger and detailed trace history'],['GET /api/propagation/{trace_id}','Propagation DAG data and diagnostic digest'],['POST /api/traces/{trace_id}/heal','Run adaptive healing on a trace'],['POST /api/benchmark/self-heal','Baseline versus adapted benchmark'],['GET /api/analytics and /api/dashboard/stats','Aggregated operational metrics'],['GET /api/report/{trace_id}','Downloadable Markdown forensics report']], [55*mm,108*mm])]
S += [P('The client view shows the corrected answer, status, edits, and optional download. Developer tools reveal Forensics, Math and DAG, Telemetry and Trace DB, Fault Injection Lab, and Benchmark or JSONL export capabilities.')]

S += [PageBreak(),P('11. Testing and Evidence','H1x'),P('The repository includes unit, integration, provider, tracing, storage, writing, document, and UI tests. The historical project summary reported 184 passed tests across 13 test files. The latest focused verification for provider and writing changes passed 45 backend tests and five browser-script UI tests, with only deprecation and pytest-cache warnings.')]
S += [T([['Evidence','Result','Interpretation'],['Focused backend verification','45 passed','Provider, writing, DOCX, storage, API, and pipeline behavior'],['Focused UI verification','5 passed','Client task, uploads, PDF choice, and model selector'],['Saved short writing regression','20/20 expected strings; 4/4 clean controls','Small labelled check, not a general accuracy estimate'],['Live Qwen short run','8/8 expected strings; 4/4 clean controls; 19.23 s','Local demonstration result'],['Long writing artifact','13,039 characters, 44 edits, 9/10 parts passed, final partial','Shows correction and incomplete verification'],['Live Gemini smoke test','Corrected sentence and preserved 4001 and 250 ms; PDF HTTP 200','Provider and export path work']], [47*mm,43*mm,73*mm])]
S += [P('How to interpret these numbers','H2x')]+bullets(['A reference-string match does not prove exact document equivalence.','An edit count measures activity, not quality.','A passing review means no known issue was found by the implemented checks.','A model score is evidence for diagnosis, not a factual guarantee.','The long artifact is correctly reported as partial when one reviewer response could not be verified.'])

S += [P('12. Demonstration Procedure','H1x'),P('Use a short input during the final review. It is easier to verify line by line and completes quickly.')]
S += [P('Suggested demo input','H2x'),P('The storage nodes runs on port 4001. Each layer have a separate responsibility. The median response time was 250 ms. The system does not maintain replicated copies.','Codex')]
S += [P('Expected demonstration','H2x')]+bullets(['Open http://localhost:8001.','Select Gemini (cloud) or Qwen (local). Select the PDF option if you want a downloadable result.','Run Improve writing and show the corrected preview.','Point out that nodes runs becomes nodes run and layer have becomes layer has.','Confirm that 4001, 250 ms, and the phrase does not maintain replicated copies remain unchanged.','Open What was checked or corrected to show the edit list.','Open Developer tools and show writing spans, review score, status, and rejected edits.','Download the PDF and open it to show the formatted output.'])
S += [P('Core forensic demo','H2x')]+bullets(['Turn on Developer tools, choose a preset, select a fault step such as Extraction, and run the forensic pipeline.','Show Root Cause Origin, Downstream Domino Effect, Propagation Score, RCC, and the recommended repair.','Explain that the system traces the semantic change instead of only reporting an HTTP error.'])

S += [P('13. Limitations and Future Scope','H1x'),P('The following statements are safe to use in the review.')]
S += [T([['Current limitation','Future direction'],['No guarantee of perfect grammar','Human-reviewed corpus with missed-error and harmful-edit metrics'],['No automatic scientific fact validation','Evidence retrieval and domain-specific verification'],['Same model may edit and review','Independent reviewer model and disagreement workflow'],['PDF and pasted text receive new typesetting','Layout-aware PDF reconstruction and visual regression checks'],['Scanned PDF extraction needs OCR','OCR pipeline with confidence and page-coordinate evidence'],['Propagation weights are heuristic','Controlled fault injection and ablation evaluation'],['Gemini depends on quota and network','Provider fallback, usage monitoring, and deployment configuration']], [59*mm,106*mm])]
S += [P('The project is strongest as an explainable semantic observability and repair prototype. Its value is the connection between intermediate evidence, diagnosis, and repair handling. Accuracy claims should remain bounded by the available test corpus.','Callout')]

S += [P('14. Viva Questions and Short Answers','H1x')]
S += [T([['Question','Answer'],['What problem does the project solve?','It diagnoses semantic failures inside multi-step LLM pipelines and identifies the stage that likely changed the answer.'],['Why are normal APM tools insufficient?','They record infrastructure behavior. They do not judge whether an intermediate LLM output preserved meaning.'],['What is a span?','A recorded execution step containing input, output, prompt, latency, status, and semantic score.'],['What is Propagation Score?','A distance-decayed estimate of downstream degradation from one span to a later span.'],['What is RCC?','A ranking score combining local failure severity at 60 percent and downstream impact at 40 percent.'],['Why use an LLM judge?','It provides structured semantic assessment for outputs that are difficult to evaluate with exact string matching.'],['Can the system guarantee correctness?','No. It reports bounded verification and exposes needs_review or partial states when checks are incomplete.'],['How does healing work?','A diagnosed failure type generates a prompt or decoding recommendation, then baseline and adapted behavior are compared.'],['Why keep Qwen if Gemini is available?','Qwen provides local, private, offline fallback. Gemini provides cloud inference when network and API quota are available.'],['What is the strongest demo?','A short paragraph with known errors, a preserved technical value, a trace explanation, and a downloadable PDF.'],['Does it use Docker?','No. The project runs directly with Python and Uvicorn, with Ollama as a separate local service.'],['What is future work?','Independent evaluation, factual verification, better layout preservation, OCR, and model comparison.']], [57*mm,108*mm])]

S += [P('15. Setup and Recovery Commands','H1x'),P('From PowerShell in the project directory:')]
S += [P('.\\.venv\\Scripts\\Activate.ps1\npython -m uvicorn server:app --host 127.0.0.1 --port 8001\n\n# Local model service in a separate terminal\nollama serve\n\n# Focused verification\n.\\.venv\\Scripts\\python.exe -m pytest tests/test_gemini_proofreading.py tests/test_writing_pipeline.py tests/test_proofreading.py tests/test_docx_editor.py tests/test_smart_input_and_providers.py tests/test_api.py -q','Codex')]
S += [P('Environment values','H2x'),P('GEMINI_API_KEY is stored in the local .env file and must not be committed. GEMINI_MODEL defaults to gemini-3.5-flash-lite. OLLAMA_BASE_URL defaults to http://localhost:11434. The web interface is available at http://localhost:8001 in the demonstrated configuration.')]
S += [P('Final speaking point','H2x'),P('FailureForensicsTool does not only ask whether the final answer looks good. It records intermediate semantic changes, measures how a failure can travel through the pipeline, ranks likely origins, and makes repair decisions inspectable. That is the core idea to emphasize during the review.','Callout')]

doc.build(S)
print(OUT)
