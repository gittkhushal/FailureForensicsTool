from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.shared import Pt, Inches
from docx.oxml.ns import qn
from openpyxl import load_workbook
base=Path('output/TYH14 EDI Project Report.docx')
d=Document(base); old=[p.text for p in d.paragraphs]; oldtabs=[deepcopy(t._tbl) for t in d.tables]
w=load_workbook(next(Path('outputs').rglob('*filled.xlsx')),data_only=True).active
body=d._element.body
for node in list(body)[12:]:
 if node.tag!=qn('w:sectPr'):body.remove(node)
def p(text): return d.add_paragraph(text)
def h(n,title,fresh=False):
 z=d.add_heading(f'{n}. {title}',1)
 z.paragraph_format.page_break_before=fresh
def sub(s):d.add_heading(s,2)
def oldp(*ids):
 for i in ids:p(old[i])
def tab(rows,widths=None):
 t=d.add_table(rows=0,cols=len(rows[0]));t.style='Table Grid'; t.autofit=False
 if widths:
  for c,width in zip(t.columns,widths):c.width=Inches(width)
 for i,row in enumerate(rows):
  for j,(c,v) in enumerate(zip(t.add_row().cells,row)):
   if widths:c.width=Inches(widths[j])
   pp=c.paragraphs[0];pp.paragraph_format.space_after=Pt(3);pp.paragraph_format.space_before=Pt(2);pp.add_run(str(v)).bold=(i==0)
def reuse(i):body.sectPr.addprevious(oldtabs[i])
h(1,'Introduction',True);oldp(15,17)
h(2,'Problem Statement and Objectives')
p('When a pipeline produces an unsupported conclusion, the team needs to identify the earliest stage that introduced or omitted a material fact. A final score cannot distinguish a faulty extraction from a summary that misread an accurate extraction.')
oldp(19,20)
h(3,'Literature Review',True)
sub('Tracing an execution')
p('Dapper [1] records the path a request takes through a distributed application. FailureForensicsTool adopts its trace-and-span structure and records the text exchanged at each stage. In the financial example, elapsed time shows when extraction ran. Comparing the source with the extracted assertions reveals the omitted loss.')
sub('Evaluating generated language')
p('G-Eval [2] studies the use of model-based criteria to evaluate generated text against human judgments. The project applies that idea to individual stages, where extraction fidelity and summary completeness call for different questions. Zheng and colleagues [3] identify biases involving answer position, verbosity and a judge’s preference for its own outputs. These findings motivate keeping the judge’s reasons and source passage alongside its score.')
sub('Using feedback to revise an answer')
p('Self-Refine [4] uses feedback on a first response to produce another candidate. FailureForensicsTool adds checks suited to a document workflow: a proposed edit must match a source passage, protected details must survive, and a repair can be compared against stored cases. The published findings motivate this design. Its performance on local Qwen models requires separate measurement.')
h(4,'System Architecture',True)
reuse(0);sub('Execution and storage');oldp(25,26);sub('Client and developer interfaces');oldp(28)
h(5,'Methodology',True)
sub('Detecting and ranking failures');oldp(32,33,35)
sub('Testing repairs and editing documents');oldp(37,43,45)
h(6,'Environment',True)
p('The development system runs Python, FastAPI and Uvicorn on a laptop with an NVIDIA GeForce RTX 4050 Laptop GPU and 6 GB of video memory. Ollama serves Qwen locally. SQLite holds structured execution records. The browser interface accepts pasted text and supported Word and PDF uploads.')
p('Inference consumes electricity, and retained traces use disk space. Skipping the model judge for successful deterministic intake removes one inference call per analysis run. The project records elapsed time but has no metered energy or carbon measurements.')
h(7,'Sustainability')
p('The team can maintain the project by rerunning stored examples after a model, prompt or parser change. The examples include clean text because an update that corrects more errors may also introduce unnecessary edits. SQLite and a replaceable model provider allow the application and its regression data to remain usable across model changes.')
p('For longer documents, bounded parts and limited repair attempts constrain work per review. To assess the resource trade-off, a future run could record energy per document, parts accepted and new errors on the same input set before and after a change.')
h(8,'Safety',True)
p('A language edit can change the substance of a claim. Replacing “may improve” with “improves,” removing a negation or changing a unit can mislead a reader even when the sentence is grammatical. The editor checks protected content and ties proposed changes to source passages. When a reviewer cannot locate its own evidence, the document can return with partial verification.')
p('Clinical and financial presets exercise failure handling. For consequential use, a qualified reader must compare the result with the source. Document owners should also inspect exported equations, tables and column order, especially when the source was a PDF.')
h(9,'Ethics')
p('Trace records can contain names, unpublished findings and raw user text. The development log identifies anonymization, encryption at rest and access auditing as unverified [7]. Before sharing a deployment, the operator should establish who may inspect traces, how long they are retained and how a user can request deletion.')
p('A user submitting someone else’s document should have permission to process it. Selecting a remote model changes where the text is sent. For academic work, the author remains responsible for factual claims, citations and final edits. The proofreading workflow does not establish originality.')
h(10,'Cost',True)
p('The development log records local inference on an existing laptop [7]. It supports the following cost breakdown.')
tab([['Resource','Basis for the development run'],['Local model calls','Zero per-call API charge through local Ollama.'],['Laptop and storage','Existing equipment and local disk. Purchase cost and depreciation were not recorded.'],['Electricity','Usage was unmetered. No rupee amount is available.'],['Word-to-PDF conversion','The log assumes an existing Word license. Incremental license cost was not recorded.']],[1.8,4.15])
p('Total operating cost remains undetermined. Estimating it would require measured power and runtime, the applicable electricity tariff and any incremental licensing or hosting charges.')
h(11,'SDG Goal')
p('The project workbook identifies three Sustainable Development Goals [6]. SDG 9 (Industry, Innovation and Infrastructure) relates most directly to the project: saved spans make a software failure easier to investigate. SDG 12 (Responsible Consumption and Production) relates to reusing stored cases and limiting repeat inference. SDG 16 (Peace, Justice and Strong Institutions) relates to retaining evidence and exposing unresolved decisions for review. These links describe intended contributions. The project has not measured social or environmental impact.')
h(12,'Results and Discussion',True)
p('The project evidence summary [5] records separate checks of software behavior, short text corrections and a longer document.')
reuse(1);oldp(50)
p('The long document contained 13,039 characters. Its 44 edits removed all 27 tracked agreement patterns, yet the saved output still contained “can also becomes” and a duplicated period. The 20 short checks tested the presence of expected strings. They do not estimate whole-document accuracy. The project also lacks an independently labelled set of failures for evaluating the root-cause ranking.')
h(13,'Conclusion');oldp(54,52)
h(14,'References',True)
for line in ['[1] B. H. Sigelman et al., “Dapper, a Large-Scale Distributed Systems Tracing Infrastructure,” Google Research, technical report, 2010. research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/','[2] Y. Liu et al., “G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment,” Proceedings of EMNLP, 2023, pp. 2511-2522. doi:10.18653/v1/2023.emnlp-main.153.','[3] L. Zheng et al., “Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena,” Advances in Neural Information Processing Systems, vol. 36, 2023. arXiv:2306.05685.','[4] A. Madaan et al., “Self-Refine: Iterative Refinement with Self-Feedback,” Advances in Neural Information Processing Systems, vol. 36, 2023. arXiv:2303.17651.','[5] TYH14, FailureForensicsTool project manuscript and evaluation evidence summary, output/ieee-paper/main.tex and evidence-summary.json, 2026.','[6] TYH14, SDG and CO-PO-PSO Mapping, AY 2026-27, Semester I, worksheet G1, rows 9-39.','[7] TYH14, Student Project Logbook, project completion log, security and privacy checks, and cost analysis, 2026.']:p(line)
h(15,'SDG Mapping',True)
p('The six factor ratings below reproduce the semester workbook [6]. Ratings range from 1 (very low relevance) to 5 (very high relevance). The mean gives each factor equal weight. The ratings are proposed for guide review.')
tab([['SDG','Environ.','Sustain.','Safety','Security','Ethics','Cost','Mean']]+[[str(i-9)]+[w.cell(i,c).value for c in range(2,9)] for i in range(10,27)],[.60,.85,.85,.72,.85,.72,.65,.72])
p('Goals 9, 12 and 16 each average 3.50 with different profiles. Goal 12 receives its strongest rating in ethics, while Goal 16 also rates highly in safety and security. All other goals carry the baseline relevance rating in the workbook.')
h(16,'CO-PO-PSO Mapping',True)
p('Course outcomes (CO), program outcomes (PO) and program-specific outcomes (PSO) follow worksheet G1 [6]. The proposed correlations use 0 for no direct link, 1 for low, 2 for moderate and 3 for strong.')
p('CO1 covers problem identification, CO2 requirements and feasibility, and CO3 team formation and responsibility. CO4 covers system and software design, CO5 software development, and CO6 verification and validation.')
for title,cs in [('Program outcomes 1-6',range(2,8)),('Program outcomes 7-12',range(8,14)),('Program-specific outcomes',range(14,18))]:
 sub(title);tab([['CO']+[w.cell(31,c).value for c in cs]]+[[f'CO{i-31}']+[w.cell(i,c).value for c in cs] for i in range(32,38)])
out=base.with_name('TYH14 EDI Project Report - Complete.docx');d.save(out)
assert len([p for p in Document(out).paragraphs if p.style.name=='Heading 1'])==16
