from docx import Document
from docx.shared import Pt
from docx.oxml import OxmlElement
from pathlib import Path
from openpyxl import load_workbook

d=Document('D:/Downloads/Student LogBook.docx')
p=d.paragraphs
sheet=load_workbook(next(Path('outputs').rglob('*FailureForensics_filled.xlsx')),data_only=True).active
def put(t,r,c,v):
    para=d.tables[t].cell(r,c).paragraphs[0]
    run=para.runs[0] if para.runs else para.add_run()
    run.text=str(v)
    for rest in para.runs[1:]: rest.text=''
def rows(t,data,start=0):
    for i,row in enumerate(data,1):
        for j,v in enumerate(row,start): put(t,i,j,v)
for i,v in [(3,'Third Year, Computer Engineering / ______'),(4,'EDI'),(5,' '.join(sheet['F2'].value.split())),(6,'AI observability, software testing and document processing')]:
    p[i].runs[-1].text=v
p[2].runs[4].text=' 2026–27'
p[2].runs[7].text=' I'
p[10].add_run(sheet['D2'].value)
p[7].add_run('Group TYH14 · Weekly sequence drafted for team confirmation.').italic=True
for r in range(1,5):
    for c,v in [(0,r),(2,sheet.cell(r+1,2).value),(3,sheet.cell(r+1,3).value)]: put(0,r,c,v)
weeks=[
('Define the failure to investigate.','Choose a document workflow.','Identified unsupported claims that survive a successful request.','Selected extraction, classification and summary as observable stages.'),
('Define a trace record.','Specify evidence for each stage.','Linked each span to its parent trace and step index.','Recorded stage inputs, outputs, errors and elapsed time.'),
('Build the analysis pipeline.','Prepare contrasting inputs.','Connected intake, extraction, classification and summarization.','Added financial, clinical, security and clean scenarios.'),
('Evaluate intermediate outputs.','Distinguish model outages from low scores.','Recorded judge scores, issues and reasoning for model stages.','Skipped model judging for successful deterministic intake.'),
('Identify failing stages.','Rank likely origins of a cascade.','Flagged scored stages below 0.70 and computed propagation scores.','Combined local severity and downstream impact to rank candidates.'),
('Design repairs for recurring failures.','Compare repairs on stored cases.','Added grounding prompts for unsupported extractions.','Compared baseline and adapted runs and counted new regressions.'),
('Build a client-facing result.','Expose diagnostic evidence to developers.','Separated client answers from developer trace views.','Added access to step outputs, scores and repair history.'),
('Accept longer source documents.','Handle Word and PDF input.','Added text extraction and bounded processing for longer inputs.','Kept document analysis and paper review selectable.'),
('Produce a corrected document.','Preserve existing Word structure.','Applied small edits to eligible Word text and protected complex content.','Added optional PDF export and a change list.'),
('Strengthen grammar correction.','Guard numbers and technical claims.','Added agreement checks and source-position edits.','Checked numbers, citations, units and negation before accepting edits.'),
('Check residual errors.','Record incomplete reviews.','Added a review pass and up to two targeted repairs per part.','Marked parts unverified when reviewer evidence could not be matched.'),
('Evaluate the implementation.','Document results and limitations.','Verified 63 focused tests across five test modules.','Prepared an IEEE paper draft and the project SDG mapping.')]
for n,(i,w) in enumerate(zip([i for i,q in enumerate(p) if q.text.startswith('Week No.')],weeks),1):
    p[i].runs[0].text=f'Week No.: {n}'
    for off,v in zip((6,9,14,17),w):
        run=p[i+off].add_run(v);run.font.size=Pt(10)
rows(1,[('Trace silent errors across document stages.',),('Four ordered stages with trace and span records.',),('Implemented intake, model stages and semantic evaluation.',),('Prepared four contrasting demonstration scenarios.',),('Recorded stage contracts and score definitions.',)],1)
rows(3,[(x,) for x in ['Accept pasted prose, Word and PDF files.','Separate client results from developer traces.','Implemented guarded proofreading and optional PDF export.','Prepared 16 error cases and four clean controls.','Used pretrained Qwen locally with a separate review pass.','63 focused software checks passed.','Drafted IEEE paper and completed the SDG mapping.']],1)
for t in (2,4):
    rows(t,[('Open','Energy use has yet to be measured.'),('Yes','Reusable local model and stage interfaces.'),('Yes','Stage failures are recorded.'),('Yes','Trace storage retains document text and requires access control.'),('Yes','Scores and limitations accompany diagnoses.'),('Yes','Local inference avoids per-call fees.'),('Yes','Tests cover propagation and root ranking.' if t==2 else 'Writing and Word-editing checks cover protected content.')],1)
for i,v in enumerate(['Local inference uses laptop GPU, RAM and disk.','Energy per run has yet to be measured.','Long inputs are processed in bounded parts.','Tracing and evaluation serve both workflows.','Electricity use and emissions remain unquantified.'],616):p[i].runs[-1].text=p[i].runs[-1].text.split('_')[0]+v
rows(5,[('Model','Run reference cases','On model change'),('Evaluator','Check review schema','On prompt change'),('Diagnosis','Run scoring tests','On rule change'),('SQLite','Review trace retention','Monthly'),('Input parser','Check supported files','On parser change'),('Word editor','Check protected spans','On release'),('PDF export','Inspect output pages','On release'),('Dependencies','Review updates','Monthly'),('Documentation','Update limitations','On release')])
rows(6,[('Upload limits','Implemented','File and text size limits'),('Local model','Supported','Ollama on localhost'),('Trace contents','Review needed','Inputs and outputs stored'),('Authentication','Unverified','Review before shared use'),('Encryption at rest','Unverified','SQLite storage'),('Retention','Review needed','Set a deletion schedule'),('Access audit','Unverified','Check deployment controls')])
rows(7,[('Input size','Checked','Bounded chunks'),('Model outage','Handled','Partial review status'),('Meaning changes','Guarded','Numbers and negation checks'),('Human review','Supported','Change list and source text'),('Repair regression','Checked','Reject worsening repairs')])
rows(8,[('Yes','Obtain permission for third-party documents.'),('Possible','Names may occur in uploaded text.'),('Possible','Clinical or financial text may be submitted.'),('Unverified','Raw text can appear in traces.'),('Partial','Use documents the user may edit.'),('Unverified','Dependency license audit pending.'),('No','Proofreading does not detect plagiarism.')],1)
rows(9,[('Local model API','₹0 per call','₹0 per local call'),('Laptop','Existing equipment','Unrecorded'),('Electricity','Unestimated','Unmetered'),('Storage','Local disk','Unrecorded'),('Word PDF conversion','Existing license assumed','Unrecorded'),('Total operating cost','Undetermined','Undetermined')])
p[630].add_run('Reuse the local model and export accepted text without rerunning inference.')
ev={9:['Local testing','Reusable stages','Failure detection','Trace inspection','Explainable ranking','Local inference'],12:['Compute use','Bounded retries','Guarded edits','Local processing','Protected claims','Reuse results'],16:['Indirect','Review history','Unverified flags','Audit evidence','Traceable edits','Local review']}
for r in range(1,len(d.tables[10].rows)):
    label=d.tables[10].cell(r,0).text
    if label=='SDG':continue
    n=int(label.split()[1])
    for j,v in enumerate(ev.get(n,['—']*6),1):put(10,r,j,v)
for n in range(1,18):
    vals=[sheet.cell(9+n,c).value for c in range(2,9)]
    for j,v in enumerate(vals,1):put(11,n,j,v)
    if n in ev:
        for j,v in enumerate([f'SDG {n}',*vals]):put(12,list(ev).index(n)+1,j,v)
p[634].text='A dash indicates no documented project link for that factor.'
p[635].text='Relevance scale: 1 very low, 2 low, 3 moderate, 4 high, 5 very high.'
p[636].text='Proposed ratings follow the team’s semester mapping.'
p[649].add_run('SDG 9 is the closest fit because developers can trace and investigate failures in AI software. SDG 12 is a proposed link through bounded retries and reuse of results. SDG 16 is an indirect link through inspectable decisions. Energy savings and institutional impact have yet to be measured. The remaining goals have no documented direct application.')
for idx in (5,6,7,8,9,10,11,12):
    for row in d.tables[idx].rows: row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
out=Path('output/TYH14 Student Project Logbook.docx').resolve()
for i,q in enumerate(p):
    if q.text in ('Weekly Project Log','Mid Semester Project Log','End Semester Project Log','Project Completion Log'):
        q.paragraph_format.page_break_before=True
    if 17<=i<611 and not q.text.strip() and not q._p.xpath('.//w:drawing|.//w:sectPr|.//w:br'):
        q.paragraph_format.space_before=Pt(0)
        q.paragraph_format.space_after=Pt(0)
        q.paragraph_format.line_spacing=Pt(6)
    if 17<=i<556 and q._p.xpath('./w:pPr/w:numPr'):
        q._p.pPr.remove(q._p.pPr.numPr)
d.save(out)
assert len(Document(out).tables)==13
