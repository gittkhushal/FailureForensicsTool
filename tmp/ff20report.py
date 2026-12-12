from copy import deepcopy
from pathlib import Path
from io import BytesIO
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image,ImageDraw,ImageFont
import math
d=Document('output/TYH14 EDI Project Report - Complete.docx')
old=d.paragraphs; tables=[deepcopy(x._tbl) for x in d.tables];body=d._element.body
for el in list(body)[12:]:
 if el.tag!=qn('w:sectPr'):body.remove(el)
f=d.sections[0].footer.paragraphs[0];f.clear();f.alignment=1
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');f._p.append(field)
def P(s):return d.add_paragraph(s)
def H(s):return d.add_heading(s,2)
def start(i=None,s=None):
 z=d.add_heading(s or old[i].text,2 if s else 1);z.paragraph_format.page_break_before=True
def oldtext(*indices):
 for i in indices:
  st=old[i].text.replace(' [5]','').replace(' [6]','').replace(' [7]','');(H if 'Heading' in old[i].style.name else P)(st)
def tbl(rows,widths=None):
 n=len(rows[0]);t=d.add_table(rows=0,cols=n);t.style='Table Grid';t.autofit=False
 widths=widths or ([2,4] if n==2 else [6/n]*n)
 for c,x in zip(t.columns,widths):c.width=Inches(x)
 for j,row in enumerate(rows):
  cells=t.add_row().cells
  for c,x,st in zip(cells,widths,row):
   c.width=Inches(x);p=c.paragraphs[0];p.paragraph_format.space_before=Pt(4);p.paragraph_format.space_after=Pt(4);r=p.add_run(st);r.bold=(j==0)
   if j==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DCE8EE');c._tc.get_or_add_tcPr().append(sh)
def T(i):body.sectPr.addprevious(deepcopy(tables[i]))
def fig(num,title,rows,edges):
 W=1500;dy=147;hh=88;im=Image.new('RGB',(W,dy*(len(rows)-1)+hh+22),'white');dr=ImageDraw.Draw(im); pos={}
 for ri,row in enumerate(rows):
  for ci,lab in enumerate(row):
   x=(ci+.5)*W/len(row);y=10+ri*dy;bw=min(1200,W/len(row)-60)
   pos[lab]=(x,y,bw)
 for a,b in edges:
  x,y,_=pos[a];X,Y,_=pos[b];y+=hh
  dr.line((x,y,X,Y),fill='#39596a',width=5);ang=math.atan2(Y-y,X-x);dr.polygon([(X,Y)]+[(X-19*math.cos(ang+i),Y-19*math.sin(ang+i)) for i in [-.5,.5]],fill='#39596a')
 font=ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf',37)
 for lab,(x,y,bw) in pos.items():
  dr.rounded_rectangle((x-bw/2,y,x+bw/2,y+hh),radius=10,fill='#edf3f5',outline='#385360',width=3);dr.text((x,y+hh/2),lab,font=font,fill='#192d36',anchor='mm')
 buf=BytesIO();im.save(buf,'PNG');buf.seek(0);p=P('');p.alignment=1;p.add_run().add_picture(buf,width=Inches(6));p.paragraph_format.keep_with_next=True
 cap=P('Figure '+str(num)+'. '+title);cap.runs[0].italic=True;cap.alignment=1
def flow(num,title,rows):
 edges=[(a,b) for aa,bb in zip(rows,rows[1:]) for a in aa for b in bb];fig(num,title,rows,edges)
def blurb(t,s):H(t);P(s)
start(12);oldtext(13,14)
blurb('What the user receives','The client submits a passage or document and selects the task. Analysis returns findings that can be checked against the source. Proofreading returns revised prose, a review outcome and, when requested, a downloadable document. A developer can inspect the evidence behind either a successful result or an unresolved one.')
tbl([['Question about the filing','Evidence needed'],['Did revenue increase?','Compare the year-over-year percentage in the source with the extracted fact.'],['Was the quarter profitable?','Check whether the sign of the net result and its reporting basis survived extraction.'],['Where did the meaning change?','Read the first span that omits the loss, then inspect how the next stage uses the remaining facts.']])
P('This distinction matters when selecting a repair. Rewriting the final sentence may fix one answer. Recovering the missing fact at extraction gives later stages a chance to produce a consistent answer on the next run.')
start(15);oldtext(16,17,18)
H('Objectives and observable outputs')
tbl([['Objective','Criterion for inspecting a run'],['Reconstruct the execution','One trace orders the stage inputs, outputs and status records for a submitted document.'],['Detect a semantic failure','Each available judge score is associated with its stage. An issue can be compared with the exact intermediate output.'],['Follow a suspected cascade','The analysis identifies a source, a later target, their distance and the scores used for the path.'],['Prioritize an intervention','A ranked candidate links the local severity and downstream impact to a span the developer can open.'],['Evaluate a proposed repair','Baseline and adapted results are comparable on the same stored case. A failed comparison remains visible.']])
P('The synopsis frames root-cause identification as an investigation task. A practical success criterion is whether the trace lets a reader challenge the diagnosis. A plausible narrative without a matching passage provides insufficient evidence.')
start(19);oldtext(20,21,22,23,24,25)
H('How the research informs this application')
tbl([['Research question','Design choice and remaining uncertainty'],['What ran, and in what order?','A span identifies each processing step. Its duration alone cannot locate a false assertion.'],['Is the answer well supported?','A judge supplies issues and reasoning. A fluent answer can still attract a favourable judgment.'],['Did revision help?','Compare a new candidate with the source and stored cases. The same model can repeat its original oversight.']])
P('The contribution proposed in the synopsis is to connect these observations in a single investigation. The developer can follow the evidence from an initial score to a revised output without treating any individual score as an independent ground truth.')
start(26);oldtext(28)
flow(1,'Application components and the flow of execution evidence.',[['Browser interface'],['FastAPI request handler'],['Document analysis','Document proofreading'],['Stage outputs and review evidence'],['Client result','Developer inspection']])
T(0);oldtext(31)
start(s='4.1  Trace storage and retrieval')
P('A trace answers what happened during one submission. An evaluation case answers what should happen when a similar input is replayed. Treating these as separate records prevents the original failing output from becoming its own correction target.')
fig(2,'Logical relationships between execution evidence and reusable cases.',[['Execution trace','Evaluation case'],['Stage spans','Regression runs'],['Failure records'],['Propagation paths','Root candidates']],[('Execution trace','Stage spans'),('Evaluation case','Regression runs'),('Stage spans','Failure records'),('Failure records','Propagation paths'),('Failure records','Root candidates')])
tbl([['Record','Use during investigation'],['Trace and spans','Look up the trace ID, order the spans by index and compare adjacent inputs and outputs.'],['Failures and paths','Start at a flagged span. Follow its candidate downstream links and inspect the evidence for each pair.'],['Root analysis','Read the reasoning and identify the span with the largest combined score.'],['Case and regression run','Store a corrected example, then compare later runs with that reference rather than with a previous error.']])
P('SQLite supports searches by record identity. A JSON archive can preserve a complete trace for inspection. Exporting either representation can also export the submitted document text, so access to the evidence needs the same care as access to the source.')
start(32);oldtext(33,34,35)
H('Worked example of two competing candidates')
P('Suppose intake scores 1.00, extraction 0.50, classification 0.40 and summarization 0.55. These values illustrate the computation. For the last two stages the target improves, yet both stages are below threshold. The shared-failure term retains that path for inspection.')
tbl([['Candidate path','Raw term and distance','Propagation'],['Extraction to classification','(0.50 - 0.40) / 1.10','0.091'],['Extraction to summary','(0.50 x 0.45) / 1.20','0.188'],['Classification to summary','(0.60 x 0.45) / 1.10','0.245']],[2.15,2.55,1.3])
P('Using the unrounded path scores, extraction receives 0.375 after rounding, classification 0.458 and summary 0.270. Classification ranks first despite being later than extraction. To decide whether that ranking reflects the source error, compare the omitted financial fact with both spans. The method ranks influence; it does not prove where a claim first became false.')
P('A score of exactly 0.70 is outside the below-threshold rule. A missing judgment is a different condition: before interpreting a pair of scores, verify that both stages actually received a judgment.')
start(s='5.1  Failure classification and repair')
oldtext(38)
tbl([['Signal in the trace','Candidate failure','Repair to examine'],['An extracted assertion has no matching source passage.','Unsupported extraction','Require source-grounded assertions and compare the revised facts with the passage.'],['The source supports the facts but the label conflicts with them.','Misclassification','Clarify the label distinction and rerun the classification case.'],['A required finding is absent from the final response.','Incomplete output','Make the required fields explicit and check whether the missing finding appears.'],['The next stage repeats a known upstream error.','Propagation error','Revalidate incoming evidence before generating the next output.'],['There is a timeout or provider error rather than a usable response.','Runtime failure','Inspect status, elapsed time and provider availability before interpreting content.']],[2,1.55,2.45])
flow(3,'A controlled comparison uses the same input and correction target.',[['Stored evaluation case'],['Baseline pipeline','Adapted pipeline'],['Compare per-case results']])
P('A higher average can coexist with a newly broken case. The comparison therefore needs the identities of cases fixed and cases that regressed. Replaying a stored case also makes the proposed improvement inspectable after a model or prompt changes.')
start(s='5.2  Long-document review and delivery');oldtext(39,40)
flow(4,'Document review from source passages to an export decision.',[['Pasted text, PDF or DOCX'],['Extract passages and retain positions'],['Propose edits and check protected content'],['Reviewed passage','Unresolved passage']])
tbl([['Input','What survives processing'],['Pasted paragraph','The source string supplies an exact location for a replacement. Check that the original phrase occurs at that position.'],['Word document','Eligible text runs can be edited inside the original package. A complex Word object may need separate author review.'],['PDF','Text extraction supports prose review. Columns, equation layout and captions may lose their visual relationship.']])
P('The long-document helper prefers paragraph or sentence boundaries and records the start and end of each part. The analysis aggregator keeps source offsets with citations and lists any parts without verified findings. This prevents a result for nine parts from being presented as coverage of ten.')
start(41);oldtext(42,43)
tbl([['Layer','Development configuration and role'],['Model runtime','Ollama on the local machine. The synopsis specifies Qwen 2.5 7B Instruct for generation and judging.'],['Application','Python and Pydantic represent typed records. FastAPI handles requests from the primary browser interface. Streamlit supplies a secondary inspection interface.'],['Storage','A local SQLite database supports record lookup. JSON archives retain structured traces and evaluation cases.'],['Document boundary','The parser checks uploaded file size against a 10 MiB ceiling and extracted text against a 250,000-character ceiling.'],['Device constraints','GPU memory, context length and output limits constrain a single generation. Chunking a long file also introduces boundary effects.']])
blurb('Interpreting response time','A request can include parsing, several sequential generations, judging, an optional repair and document conversion. A timing for a single model response cannot predict the whole request. When comparing settings, record model version, input length, number of parts and whether the model was already loaded.')
start(44);oldtext(45,46)
H('Maintenance plan')
tbl([['Change','Regression evidence to inspect'],['Model or provider replacement','Replay a fixed case set with the same prompts. Compare incorrect outputs, clean controls and incomplete reviews.'],['Additional pipeline stage','Confirm that span order, distances and downstream comparisons still represent the execution. Adding a stage changes the distance term.'],['Prompt or evaluator change','Retain baseline issues as well as scores. A change in scale can move cases across the threshold without improving content.'],['Parser or export change','Compare extracted paragraphs with the source file and inspect a rendered result containing tables or equations.'],['Trace retention change','Check that sufficient case evidence remains to reproduce an issue after raw traces are removed.']])
blurb('Resource consumption','The synopsis proposes reusing traces to avoid repeating exploratory runs. A saved trace can answer which assertion changed without starting the model again. It cannot show how a new prompt behaves; that question requires a controlled replay. A credible energy comparison would count both saved runs and the additional cost of judging.')
start(47);oldtext(48,49)
tbl([['Hazard','Example','Review evidence'],['Meaning reversal','A correction removes “not” from an experimental conclusion.','Compare negation and modal tokens before accepting the replacement.'],['Numerical change','A model rounds a loss or changes its sign.','Check the source number, symbol, order and surrounding accounting language.'],['Incomplete coverage','A passage fails review in a long paper.','Show which part remains unresolved and retain it for author inspection.'],['False confidence','A successful intake offsets a low extraction score in the mean.','Inspect individual stage judgments and source support.'],['Layout damage','An equation loses its relationship to a caption during PDF extraction.','Inspect the exported document against the original page.']],[1.25,2.1,2.65])
blurb('Handling a disagreement','When a judge flags a sentence, the first question is whether its quotation occurs in the candidate. If it does, examine the original passage and decide whether the proposed change preserves meaning. If the quotation is absent, record the failed review rather than editing a similar sentence elsewhere.')
start(50);oldtext(52)
P('The diagnostic record may include prompts, working text and unpublished results. Keeping inference local can reduce external transmission while leaving sensitive material on disk. A developer inspecting a saved trace can see more than the final answer shown to the client.')
tbl([['Data location','Ethical or security consideration'],['Uploaded source','Obtain permission to process the file. Avoid using identifiable clinical or student material for a demonstration.'],['Saved trace','The optional storage redactor covers selected email, phone and patient-name patterns when enabled. It cannot identify every personal detail in free text.'],['Model request','With a remote provider, the request content leaves the machine. Provider selection therefore changes the disclosure decision.'],['Downloaded artifact','A revised document may retain names, citations or embedded material from the original. The author controls onward sharing.'],['Developer interface','The synopsis treats production access control as future deployment work. Hiding a panel from the client view does not establish authorization.']])
P('Academic accountability also requires the reader to know who approved a substantive change. A model can suggest clearer grammar, but it cannot certify an experimental result from the prose alone. Keeping the source and revised passage available lets the author make that decision.')
start(53);oldtext(54);T(1);oldtext(55)
H('Estimating a future deployment')
P('For a measured session, electricity cost equals average wall power in kilowatts multiplied by elapsed hours and the applicable tariff. Measure the whole device and state whether the idle baseline was subtracted. GPU memory capacity and model latency alone do not provide the energy input to this calculation.')
tbl([['Cost driver','Quantity required for a comparison'],['Local inference','Device runtime, measured power and the number of completed documents. Include unsuccessful and repeated reviews.'],['Hosted inference','Input and output tokens per request, the number of judge and repair calls, and the selected provider tariff.'],['Review labour','Minutes an author or reviewer spends locating residual issues and checking exported pages.']])
P('A fair comparison would use the same document set and report cost per acceptable output. A cheaper run that leaves several parts unresolved shifts work to the reviewer. The saved benchmarks contain elapsed times but do not record enough financial or energy data for that comparison.')
start(56);oldtext(57)
tbl([['Goal and role','Project mechanism','Evidence to collect'],['9. Industry, Innovation and Infrastructure (primary)','Ordered spans and diagnostic records make a pipeline failure traceable.','Measure whether investigators identify the injected stage on independently labelled cases.'],['12. Responsible Consumption and Production (supporting)','Case reuse and targeted repair can reduce unnecessary reruns.','Compare model calls and energy per accepted document under a fixed workload.'],['16. Peace, Justice and Strong Institutions (supporting)','Source evidence and partial-review status make automated judgments open to challenge.','Check whether a reviewer can reconstruct a contested decision and locate the source passage.']],[1.8,2.05,2.15])
blurb('Interpreting the mapping','The synopsis names Goal 9 as primary because the implemented artifact is engineering infrastructure. Goals 12 and 16 describe possible consequences of using it well. Repeated model review itself consumes resources, and storing traces creates privacy obligations. Both trade-offs matter when assessing a proposed benefit.')
P('Section 15 gives the semester workbook ratings for all 17 goals. Equal averages for the three selected goals do not imply an equal contribution to each goal: their factor profiles differ, and the primary designation comes from project scope.')
start(58);oldtext(59);T(2)
H('Observed execution and timing')
tbl([['Saved observation','Value','Interpretation'],['Short writing set','14.61 s','Elapsed time for one saved run of the short set.'],['Long example','165.4 s','Elapsed time for one 13,039-character example, including its review workflow.'],['Tracked patterns','27 before, 0 after','Counts for specific agreement patterns in that example.'],['Edits and coverage','44 edits; 9 of 10 parts passed','One reviewer cited text absent from the candidate. The document retained partial status.']],[1.7,1.5,2.8])
P('The software checks exercise selected code paths. The short writing checks look for expected strings, including four clean controls. The long run tests whether the workflow records what it could verify under a larger workload. Combining these denominators into one percentage would obscure all three results.')
start(s='12.1  Error analysis and threats to validity');oldtext(61)
H('Reading a partial result')
P('The absent quotation in part 2 is a reviewer failure as well as a coverage gap. It gives the author no defensible location to edit. A system that substitutes the nearest phrase might modify a correct sentence. Preserving the partial status lets the author inspect that specific passage and leaves the accepted findings available for review.')
tbl([['Question still open','Evaluation design that would answer it'],['How many errors were missed?','Have independent reviewers annotate unseen documents before running the tool. Count missed edits separately from correct fixes.'],['Did a repair damage correct text?','Include already-correct passages with technical terms, units and citations. Compare the complete output with the original.'],['Does the root ranking locate a known fault?','Introduce one labelled fault at a time and record the top-ranked stage, ties and downstream changes. Include clean runs.'],['Does the exported paper preserve structure?','Render matched source and output documents. Inspect headings, tables, equations, figures and reading order page by page.']])
P('The recorded timings are descriptive observations. Model loading, device contention and passage length can affect them. Repeated runs on a specified hardware and model configuration would be necessary to report a distribution or compare providers.')
start(62);oldtext(63,64)
P('For a reviewer, the practical value of the prototype is the ability to move from a questionable statement to its source passage, the stage that first changed it and the evidence used to accept or reject a repair. For an author, the corresponding value is a revised document that identifies the limits of its review.')
d.add_heading(old[65].text,1);oldtext(66,67,68,69)
start(73);oldtext(74);T(3);oldtext(75)
blurb('Reading the factors','Environment and sustainability describe different questions: the resources consumed by a run and the ability to maintain and reuse the system over time. Safety concerns the consequences of a wrong answer. Security concerns access to inputs and traces. Ethics includes permission and accountability. Cost records feasibility in the development setting.')
start(76);oldtext(77,78)
for i in range(3):oldtext(79+i);T(4+i)
P('The strongest design and development links are supported by the pipeline, storage and review modules. Verification is supported by the regression cases and documented partial result. These values reproduce the course workbook for guide review.')
# Remove the duplicate slash in a minimal page-number footer and use consistent spacing.
out=Path('output/FailureForensics - Final Project Report.docx');d.save(out)

# Add a specific implementation or review note before the next page heading.
notes=[
('Reading a diagnosis','Compare the assertion with the original sentence before inspecting the candidate root. In the filing, a summary can state both revenue growth and the net loss correctly while giving an unsupported explanation for the loss. Testing whether the two numbers are present would miss that third error. The recorded relationships and the wording of the final conclusion therefore belong in the comparison.'),
('Boundaries of the investigation','The unit of analysis is one ordered execution. Two runs with the same input can yield different outputs, so the trace identifier matters when reproducing a claim. Similarly, a developer should distinguish the first visible error from an earlier omission: the summary may be the first stage to say the company was profitable even though extraction removed the fact that would have ruled out that conclusion.'),
('Limits of transferring research findings','The cited studies use different tasks and evaluation settings. Agreement between a judge and human preferences on open-ended dialogue does not establish that a local model can detect a changed unit in an engineering paper. For this task, the evaluation target must include factual preservation, accurate location of the edit and the absence of new errors in otherwise correct passages.'),
('Model boundary','The provider adapter receives the stage prompt and returns a response for parsing. Keeping the raw response beside the structured output helps isolate a malformed response from a valid structure containing an unsupported claim. The judge then evaluates the stage output in context. These are distinct operations even when the same local model supplies both responses.'),
('Tracing a disputed claim','To investigate one sentence, locate the summary span and search its input for the disputed assertion. If it is already present, move to classification and then extraction. If the sentence appears first in the summary, inspect what evidence the model had when it generated the sentence. Retain the trace identifier when exporting the case so that the correction can be related to the original decision.'),
('What distance changes','Two equal score drops receive different weights when one spans an extra processing step. Distance is a modelling choice: a qualifier lost during extraction can still matter greatly in the final summary. The overall propagation score averages positive paths, so a high average may describe one strong path or several similarly weighted paths. Read it together with the path count and affected stage names.'),
('Interpreting an apparent improvement','Suppose a grounding instruction recovers the missing loss in the financial case but suppresses a legitimate inference in a clean announcement. Both changes matter when choosing the next prompt. A useful regression record pairs the original and adapted passages with the expected content and distinguishes a repaired failure from a newly introduced omission.'),
('Example of a local edit','In a results section, correcting agreement in “the experiments shows” can leave a nearby sample size and citation unchanged. If the proposed replacement also changes the sample size, reject that candidate and revisit the sentence. Paragraph boundaries help locate such edits, but a citation that refers to a definition on another page still calls for document-level reading.'),
('Working within a context window','Large input support at the upload boundary does not mean that the model receives the entire paper in one prompt. Each part needs room for its source text, instructions and generated output. Splitting improves coverage but can separate an abbreviation from its earlier definition. Reading-order and cross-section issues therefore deserve their own checks when evaluating a larger context configuration.'),
('Reproducibility across changes','A reusable case needs the original input, the affected step, the incorrect result and a corrected target. Saving only the final score would lose the reason for the test. When a new version changes the wording but preserves the fact, the evaluator should examine the meaning of the difference before recording a regression. This is particularly important when summaries allow several valid formulations.'),
('Safe use of partial findings','A reviewer can accept a local grammar correction while withholding a conclusion about the rest of the document. Displaying the affected passage makes this distinction actionable. In a report containing a table of measurements, the author can approve a verb change in the caption and still compare the rendered units and cell values against the original table before submission.'),
('Visibility and consent','A team may need a case to reproduce an extraction error without needing the author’s complete paper. A short permitted excerpt containing the disputed assertion and qualifier can often reproduce the issue. The trade-off is context: removing surrounding sentences may also remove the reason the original run failed. Confirm that the reduced case exhibits the same behaviour before using it for regression.'),
('A suitable reporting unit','For short prose, cost per reviewed paragraph is easy to compare. For research papers, document length and number of review attempts vary substantially. Reporting characters processed, parts reviewed successfully and the final acceptance status alongside a monetary figure would allow a reader to distinguish a low-cost complete review from an inexpensive partial run.'),
('A concrete accountability test','Give a reviewer a source passage and a disputed final assertion. Ask them to identify the stage that introduced it, open the corresponding evidence and explain a proposed correction. Record whether another reviewer can reproduce the reasoning from the same trace. This evaluates the transparency mechanism directly, without claiming that a classroom prototype has already changed institutional outcomes.'),
('Reading the clean controls','Finding all four expected clean strings shows that those strings remained present in the output. It does not establish character-for-character preservation of each passage: an output can contain the expected sentence and append an erroneous one. A stronger clean-control test would compare the full passage, then manually adjudicate any harmless spacing or formatting differences.'),
('Separating evidence sources','A model score, an automatic string check and a human judgment can disagree for different reasons. Retaining the source, candidate and reason for rejection makes those disagreements analyzable. In particular, a lower judge score after a legitimate grammar correction should prompt inspection of the reviewer reasoning before the team changes the proofreading rule.'),
('Next experimental milestone','The next evaluation should freeze the prompts and test cases before selecting a new provider. Include passages with an unsupported assertion, a missing qualifier, clean technical prose and a document with complex layout. Judge proposed edits against independent corrections, then inspect the exported pages. This would separate gains in prose quality from gains in diagnosis and document delivery.')]
starts=[x for x in d.paragraphs if x.paragraph_format.page_break_before]
for n,(title,txt) in enumerate(notes):
 anchor=starts[n+1]
 if n==16: anchor=next(x for x in d.paragraphs if x.text=='14. References')
 anchor.insert_paragraph_before(title,style='Heading 2');anchor.insert_paragraph_before(txt)
# Use readable spacing in body paragraphs and preserve the cover signature area.
for pp in d.paragraphs[12:]:
 if pp.style.name=='Normal':pp.paragraph_format.line_spacing=1.32
d.save(out)
