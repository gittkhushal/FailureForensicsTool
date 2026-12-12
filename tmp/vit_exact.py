from pathlib import Path
from copy import deepcopy
from io import BytesIO
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches,Pt
from docx.table import Table
from openpyxl import load_workbook
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
root=Path('output'); d=Document(next(Path('D:/Downloads').glob('AI_Customer*Fixed (1).docx'))); src=Document(next(root.glob('*Final Project Report.docx')))
w=load_workbook(next(Path('outputs').rglob('*filled.xlsx')),data_only=True).active
p=d.paragraphs;ot=d.tables;st=src.paragraphs;body=d._element.body
def change(p,s):
 r=p.runs[0] if p.runs else p.add_run()
 for x in p.runs[1:]:x._r.getparent().remove(x._r)
 r.text=str(s)
def cell(c,v):change(c.paragraphs[0],v)
for i,s in {6:'FailureForensics with RAC',7:st[5].text,9:'Academic Year: 2026–27  |  Semester: I  |  Group: TY-H14',10:'Project Area: AI/ML, LLM Observability, Reliability and Explainability'}.items():change(p[i],s)
for i,(roll,name) in enumerate(zip([34,35,60,66],['Nayan Nagendra','Khushal Nagpure','Om Agarwal','Rajanee Padwal']),1):
 for c,v in zip(ot[0].rows[i].cells,['CS-H',roll,w.cell(i+1,2).value,name]):cell(c,v)
p[14].paragraph_format.space_before=Pt(43)
for el in list(body)[18:]:
 if el.tag!=qn('w:sectPr'):body.remove(el)
for s in d.sections:
 s.header_distance=s.footer_distance=Inches(.5);s.different_first_page_header_footer=True
 for ft in [s.footer,s.first_page_footer]:
  for el in list(ft._element):ft._element.remove(el)
  pp=ft.add_paragraph()
  if ft._element is s.footer._element:
   pp.alignment=A.CENTER;field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');pp._p.append(field)
def txt(i):return st[i].text
def P(s):
 pp=d.add_paragraph(s);pp.alignment=A.JUSTIFY;pp.paragraph_format.line_spacing=1.28;pp.paragraph_format.space_after=Pt(6);return pp
def old(*ids):
 for i in ids:P(txt(i))
def head(s,lev=2,page=False):
 z=d.add_heading(s,lev);z.paragraph_format.page_break_before=page;z.paragraph_format.keep_with_next=True
def ch(i,page=True):head(txt(i),1,page)
def bullet(s):
 z=d.add_paragraph(s,style='List Bullet');z.paragraph_format.space_after=Pt(4)
def steps(items):
 for n,s in enumerate(items,1):P(f'{n}.  {s}')
def caption(s,keep=True):
 z=P(s);z.alignment=A.CENTER;z.runs[0].italic=True;z.paragraph_format.keep_with_next=keep
def rows(i):return [[c.text for c in r.cells] for r in src.tables[i].rows]
def tab(n,arr,title):
 caption(title);el=deepcopy(ot[n]._tbl);body.sectPr.addprevious(el);t=Table(el,d)
 sample=deepcopy(t.rows[1]._tr)
 for r in list(t.rows)[1:]:el.remove(r._tr)
 for j,values in enumerate(arr):
  if j:el.append(deepcopy(sample))
  tr=t.rows[j]
  for c,v in zip(tr.cells,values):cell(c,v)
  tr._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
 t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
def pic(i):
 embedded=st[i]._p.xpath('.//a:blip')[0].get(qn('r:embed'));part=src.part.related_parts[embedded]; pp=P('');pp.alignment=A.CENTER;pp.paragraph_format.keep_with_next=True;pp.add_run().add_picture(BytesIO(part.blob),width=Inches(5.9));caption(txt(i+1),False)
ch(12);old(13,14);head('1.1 Project Scope')
for s in ['Record stage inputs and outputs for document analysis.','Evaluate extracted assertions, classifications and summaries against their inputs.','Rank candidate sources of a failure and test a targeted repair.','Proofread supported documents, retain review coverage and provide an optional export.']:bullet(s)
head('1.2 Intended Users');old(16,19)
ch(20);head('2.1 Problem Statement');old(21,27);head('2.2 Objectives');steps([r[0]+'. '+r[1] for r in rows(1)[1:]]);head('2.3 Expected Outcomes');old(23,25)
ch(28);old(30,32,34);head('3.1 Identified Project Gap');old(36,38);head('3.2 Related Concepts')
tab(1,[['Concept','Contribution to the project','Relevance'],['Distributed tracing','Records a sequence of spans.','Locates the inputs and outputs of one execution.'],['Model-based assessment','Associates a judgment with a stage.','Provides evidence to inspect a suspected omission.'],['Iterative refinement','Uses feedback to generate an alternative.','Allows a comparison with the original and a reference.']],'Table 3.1. Related concepts and their relevance.')
ch(39);old(40);pic(41);head('4.1 Major System Modules')
tab(2,[['Module','Main responsibility'],*rows(3)[1:],['Evaluator','Scores available model outputs and records issues.'],['Failure analysis','Classifies failures and ranks candidate source spans.'],['Feedback and storage','Compares repairs and persists cases and run evidence.']],'Table 4.1. System modules and responsibilities.')
head('4.2 System Flow',page=True);steps(['Normalize the submitted document and create a trace.','Extract assertions, classify the document and generate a summary.','Record each step and evaluate generated content.','Inspect failing stages, score downstream paths and rank likely origins.','Compare a candidate repair with the baseline and retain the review outcome.']);pic(48);old(47,50,52)
ch(53);head('5.1 Intake and Extraction');P('Intake normalizes the document text. Extraction then records entities, numerical facts and relationships so the developer can compare each assertion with its source.');head('5.2 Classification and Summarization');P('Classification assigns labels to the extracted content. Summarization uses these intermediate results to produce findings. An omission can therefore affect both the assigned category and the final conclusion.');head('5.3 Semantic Evaluation and Failure Propagation');old(55,56,58)
tab(1,rows(5),'Table 5.1. Illustrative propagation scores.');old(59,60)
head('5.4 Failure Classification and Root-Cause Analysis',page=True);old(62)
tab(3,rows(6),'Table 5.2. Failure evidence and candidate repairs.')
head('5.5 Adaptive Repair and Regression');old(64);pic(65);old(67)
head('5.6 Guarded Document Review',page=True);old(71,75);pic(73);head('5.7 Results Presentation');old(72)
head('5.8 Technology Stack');tab(3,[['Layer','Technology','Role'],['Interface','HTML, CSS, JavaScript','Document submission, results and developer tools.'],['Service','FastAPI and Pydantic','Request routing and typed records.'],['Inference','Ollama and Qwen 2.5','Local generation and judging.'],['Persistence','SQLite and JSON','Searchable records and trace archives.']],'Table 5.3. Technologies and roles.')
ch(78);old(79,80,82);head('6.1 Environmental Considerations');old(84)
for s in ['Compare settings on the same documents and record the number of model calls.','Count incomplete runs and retries when estimating resource use.','Record input length, model configuration and whether the model was loaded.','Measure electricity at the device before estimating energy per accepted document.']:bullet(s)
old(90)
ch(85);head('7.1 Technical Sustainability');old(86);head('7.2 Operational Sustainability');old(92);head('7.3 Economic Sustainability');old(87);head('7.4 Sustainability Measures')
steps([r[0]+'. '+r[1] for r in rows(9)[1:]])
ch(93);old(94,95);head('8.1 Safety Measures')
tab(3,rows(10),'Table 8.1. Document hazards and supporting checks.');old(97,99)
ch(100);old(101,102);head('9.1 Privacy, Consent and Accountability')
tab(2,rows(11),'Table 9.1. Data handling and ethical considerations.');old(103,105)
ch(106);old(107);tab(4,rows(12),'Table 10.1. Development resources and recorded cost basis.');old(108);head('10.1 Cost-Control Measures')
for s in ['Replay saved cases when a model or prompt changes.','Use existing spans for diagnosis before repeating model calls.','Include energy, retries, licensing and human review when comparing deployment options.']:bullet(s)
old(110,111)
ch(114);old(115)
for i,r in enumerate(rows(14)[1:],1):
 head('11.'+str(i)+' SDG '+r[0].split(' (')[0]);P(r[1]+' '+r[2])
tab(5,[['SDG','Relevance','Project contribution'],['9','Primary','Trace and inspect failures in multi-step AI infrastructure.'],['12','Supporting','Reuse evidence and target repeat inference.'],['16','Supporting','Retain reasons and evidence for contested decisions.']],'Table 11.1. Contributions to the selected goals.');old(117,118)
ch(121);old(122)
tab(6,rows(15),'Table 12.1. Results recorded for the prototype.')
tab(6,rows(16),'Table 12.2. Timing and coverage in the saved writing runs.');old(124,126)
head('12.1 Discussion',page=True);old(128,130,131)
tab(2,rows(17),'Table 12.3. Unresolved questions and evaluation designs.');old(133)
ch(134);old(135,136,137);head('13.1 Future Scope')
for s in ['Evaluate corrections against an independently reviewed dataset.','Test root-cause rankings on controlled faults and clean traces.','Compare model providers on identical inputs and inspect harmful edits.','Check complex tables, figures and equations after export.']:bullet(s)
ch(140,False);old(141,142,143,144)
ch(145);old(146)
tab(7,[[w.cell(r,c).value for c in range(1,9)] for r in range(9,27)],'Table 15.1. SDG performance matrix.');old(147,149)
ch(150);old(151,152)
tab(8,[[w.cell(r,c).value for c in range(1,18)] for r in range(31,38)],'Table 16.1. CO-PO-PSO mapping.');old(156)
head('Evidence for the course outcomes')
tab(2,[['Course outcome','Project evidence'],['Problem identification','The financial scenario distinguishes an omitted fact from a downstream error.'],['Requirements and feasibility','The prototype accepts local documents and records limits on context and review.'],['Team formation and responsibility','The semester logbook records team milestones for guide review.'],['System and software design','Trace, span and failure models link the analysis stages.'],['Software development','Pipeline, storage and user interfaces support a complete document run.'],['Verification and validation','Focused software checks and stored writing cases distinguish completed and partial review.']],'Table 16.2. Evidence supporting the course mapping.')
d.core_properties.title='FailureForensics with RAC';d.core_properties.author='TY-H14';d.core_properties.subject='EDI Project Report';d.core_properties.comments=''
out=root/'FailureForensics - VIT Format.docx';d.save(out)

