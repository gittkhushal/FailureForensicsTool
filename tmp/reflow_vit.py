from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from pathlib import Path
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
d=Document('output/FailureForensics - VIT Format.docx')
body=False
for p in d.paragraphs:
 first=p.text.strip()=='1. Introduction'
 if first:body=True
 if not body:continue
 p.paragraph_format.page_break_before=first
 if p.style.name.startswith('Heading'):
  p.paragraph_format.space_before=Pt(10)
  p.paragraph_format.space_after=Pt(5)
  p.paragraph_format.keep_with_next=True
 if p.style.name=='Normal' and p.alignment==A.JUSTIFY:
  p.paragraph_format.line_spacing=1.35
for t in d.tables[1:]:
 for i,r in enumerate(t.rows):
  for c in r.cells:
   for p in c.paragraphs:
    p.alignment=A.LEFT
    p.paragraph_format.space_before=Pt(2.5)
    p.paragraph_format.space_after=Pt(2.5)
    p.paragraph_format.line_spacing=1.08
    p.paragraph_format.keep_with_next=(i==0)
    for run in p.runs:
     run.font.name='Times New Roman'
     run.font.size=Pt(8 if len(r.cells)>8 else 9 if len(r.cells)==8 else 11)
out=Path('output/FailureForensics - Print Layout.docx');d.save(out)
def add(anchor,section,paras):
 target=next(p for p in d.paragraphs if p.text==anchor)
 z=target.insert_paragraph_before(section,style='Heading 2')
 z.paragraph_format.keep_with_next=True
 for s in paras:
  z=target.insert_paragraph_before(s);z.alignment=A.JUSTIFY;z.paragraph_format.space_after=Pt(6);z.paragraph_format.line_spacing=1.35
add('5. Methodology','4.3 Reading the evidence for one request',[
'A developer investigating a disputed sentence starts by selecting the trace for the original submission. Opening a later rerun can be misleading because the model may produce different wording. The summary span identifies the exact input that the summarizer saw. If that input already contains the disputed statement, the investigation moves to classification and extraction. If the input contains the right facts, the summarizer is a more plausible point of intervention.',
'Consider the financial filing used as a demonstration. An extraction can preserve revenue growth and the restructuring charge but drop the fact that the quarter ended in a loss. The classifier may then label the release favourable, and the summary may repeat that label. A developer can check three separate pieces of evidence: the loss in the original source, its absence from extraction and the profitable interpretation in the summary. Those observations support a specific repair to the extraction prompt.',
'A different trace could end with the same wrong sentence even though extraction preserved the loss. In that case, repairing extraction would target the wrong component. Comparing intermediate records makes it possible to distinguish these two explanations. The regression case should preserve the relevant source wording and specify which fact must appear in the repaired output.'])
add('5.8 Technology Stack','5.7.1 Coverage of a long document',[
'The long-document analysis helper assigns a start and end position to each part and prefers paragraph or sentence boundaries when they fit. The positions matter for repeated text: an assertion can occur in both an abstract and a results section, and a quotation from one occurrence does not automatically support the other. When the findings are combined, the part identifier helps the reader recover the surrounding passage.',
'The aggregator can include verified findings from some parts even when others remain unresolved. For example, if part two contains a limitations paragraph that could not be verified, conclusions drawn from the other parts should carry that qualification. Retaining the failed part number tells the reader exactly where coverage ends. A document-wide average would conceal this distinction.',
'Proofreading presents a different question. A sentence may need only a change in subject–verb agreement while retaining a citation marker, a value and a unit. A replacement that changes all four may sound smoother but gives the author several new facts to check. The protected-content checks narrow the proposed edit, and the author can compare the rendered page with the original for changes to tables, captions and equations.'])
add('13. Conclusion','12.2 Interpreting the regression evidence',[
'A stored case needs a clearly stated expectation. For the financial example, a suitable expectation requires an increase in revenue and a net loss to appear together. A test that searches only for the revenue figure can pass a sentence that reverses the outcome. A stricter test can check both the figure and the relation between the figure and the claim. For open-ended summaries, several phrasings can express that relation correctly.',
'Clean controls test a separate failure mode. If a sentence is already grammatical, an extra qualifying word may narrow its scientific claim even though the original wording remains somewhere in the revised passage. Comparing the whole clean passage gives a reviewer a chance to detect that insertion. Each case should therefore distinguish required changes, acceptable alternatives and content that should remain stable.',
'The stored results support a bounded conclusion: the recorded short checks passed, and the longer run exposed an incomplete review. A stronger study would assign unseen documents to independent reviewers, adjudicate disagreements, and record missed corrections and newly introduced errors separately. For the diagnostic ranking, the corresponding experiment would inject faults at known stages and compare those labels with the first-ranked candidate.'])
d.save(out)

t=d.tables[-1]
for r in t.rows[:-1]:
 for c in r.cells:
  for p in c.paragraphs:p.paragraph_format.keep_with_next=True
target=next(p for p in d.paragraphs if p.text=='Evidence for the course outcomes')
target.paragraph_format.keep_with_next=True
for title,txt in [('Reviewing the design and implementation evidence','For CO4 and CO5, follow one document from its intake record through its extraction, classification and summary. Identify which fields cross each boundary and where the corresponding judgment is stored. Then open the same run through the developer interface. A reviewer can use this comparison to check both the architecture and its implementation against a single, identifiable execution.'),('Reviewing the verification evidence','For CO6, inspect one expected correction, one clean control and the unresolved passage from the long-document run. Each provides different evidence: the first checks whether the required edit appears, the second checks preservation of correct writing, and the third shows how incomplete review is reported. Together they explain the basis for the verification mapping and its limits.')]:
 d.add_heading(title,2);d.add_paragraph(txt)
d.save(out)
