from docx import Document
from pathlib import Path
ref=Document('D:/Downloads/GreenSched_LogBook.docx')
src=Document('output/TYH14 Student Project Logbook.docx')
p=ref.paragraphs
s=src.paragraphs
def replace(para,text):
    runs=para.runs or [para.add_run()]
    runs[0].text=text
    for r in runs[1:]: r.text=''
def setp(i,text): replace(p[i],text)
for i,j in [(2,3),(4,5),(5,6),(7,10),(203,613),(215,630),(222,649)]:setp(i,s[j].text)
for i,val in {6:'Group Members Details   |   TYH14',8:'Industry Mentor Name (if any): __________',9:'Industry Name: __________',10:'Start Date: __________',11:'Expected Completion Date: __________',14:'The entries group the team’s work by milestone. Confirm the weekly sequence and enter the actual dates before signing.',189:'Month: __________     Review date: __________',196:'Month: __________     Review date: __________',193:'For discussion with the guide: review whether the highest-ranked stage matches the point where an unsupported claim first appeared.',200:'For discussion with the guide: examine the unverified passage in the long-document test and review the proposed SDG ratings.',215:'Cost-saving strategy: '+s[630].text,223:'Project records: pipeline and failure-analysis modules, saved writing regression reports, focused test results, IEEE paper draft and TYH14 semester mapping.'}.items():setp(i,val)
for i in range(5):setp(205+i,s[616+i].text)
details=[
('Problem definition','A fluent summary can repeat an unsupported assertion.','Each stage consumes the previous stage’s output.','Compare intermediate assertions with the source.','Financial filing preset'),
('Trace design','The final answer alone gives little evidence of where meaning changed.','Intermediate decisions disappear unless captured during execution.','Store ordered span inputs and outputs under one trace ID.','Trace and span models'),
('Document analysis pipeline','A failed generation can leave downstream steps without fields.','Each stage expects structured input.','Use deterministic fallback outputs and inspect their content.','Pipeline step implementations'),
('Semantic evaluation','A missing judge response can distort an aggregate score.','A provider outage supplies no evidence of semantic quality.','Record the evaluation error and retain the missing score.','Trace evaluator'),
('Failure propagation','Related failures can persist even when a later score improves slightly.','Score drop alone misses pairs of below-threshold spans.','Use the shared-failure term and distance decay to rank paths.','Propagation and root-cause modules'),
('Repair and regression','A new grounding instruction may damage a previously passing case.','A higher mean can conceal individual regressions.','Compare each case before accepting an adaptation.','Regression runner'),
('Client and developer views','Technical diagnostics obscured the answer in the client view.','Scores and trace records shared space with the document output.','Present the result first and expose traces in developer tools.','Browser interface'),
('Long documents','A paper exceeded the short analysis input limit.','The original input path assumed a short document.','Extract and process bounded text parts for writing review.','Document input and writing pipeline'),
('Word and PDF delivery','Extracted text loses the source Word layout.','Text extraction discards the Word package structure.','Edit eligible Word runs and export the revised document.','Word editor and PDF export'),
('Protected edits','An apparently small edit can change a number or remove a qualification.','Free-form rewriting can alter technical meaning.','Check numbers, units, negation and modal wording before applying edits.','Writing preservation checks'),
('Review and repair','One reviewer quotation was absent from its candidate passage.','The proposed issue could not be anchored to the text.','Retry validation once and flag the passage if review remains incomplete.','Saved long-document report'),
('Verification and reporting','The short regression set passed while the longer document retained errors.','Expected-string checks cover a limited set of constructions.','Report 20 of 20 short checks alongside the partial 9-of-10-part result.','Saved writing benchmarks and paper draft')]
starts=[i for i,x in enumerate(s) if x.text.startswith('Week No.')]
for n,(i,j,z) in enumerate(zip([i for i,x in enumerate(p) if x.text.startswith('Entry ')],starts,details),1):
    name,issue,cause,action,evidence=z
    setp(i,f'Entry {n:02} · {name}')
    setp(i+1,f'Week No.: ____     Date range: __________ to __________     Evidence: {evidence}')
    for a,b,num in [(4,6,1),(5,9,2),(7,14,1),(8,17,2)]:setp(i+a,f'{num}. '+s[j+b].text)
    for a,label,v in [(10,'Problem identified',issue),(11,'Root cause',cause),(12,'Solution / action',action)]:setp(i+a,label+': '+v)
for a,b in zip(ref.tables,src.tables):
    for ra,rb in zip(a.rows,b.rows):
        for ca,cb in zip(ra.cells,rb.cells):replace(ca.paragraphs[0],cb.text.strip())
ref.core_properties.title='TYH14 Student Project Log Book'
ref.core_properties.author='TYH14'
path=Path('output/TYH14 Project Logbook - Reference Format.docx')
ref.save(path)
check=Document(path)
assert len(check.tables)==13 and len(details)==12
