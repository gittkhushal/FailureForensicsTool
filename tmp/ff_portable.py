from docx import Document
from pathlib import Path
d=Document('output/FailureForensics - Updated References.docx')
def write(p,t):
 r=p.runs
 if not r:p.add_run(t);return
 r[0].text=t
 for x in r[1:]:x.text=''
p=d.paragraphs
for i,t in {
44:p[44].text.replace('Its performance on local Qwen models requires separate measurement.','The effectiveness of these checks must be evaluated for the model and document task in use.'),
47:p[47].text.replace('a local model can detect','a document reviewer can detect'),
105:'The application uses Python, FastAPI and Uvicorn to process document requests. A provider interface connects the pipeline to the configured inference service. The development configuration used Ollama with a model from the Qwen2.5 family [7]. The project also includes adapters for Gemini and Groq. SQLite stores execution records.',
107:'End-to-end processing time includes parsing, sequential model calls, evaluation and, where applicable, repair and document conversion. Comparisons should use the same documents and record the provider, model version, number of passages and model initialization time where observable.',
112:'Record the provider, model configuration, input length and number of passages.',
113:'For self-hosted inference, measure energy at the host. For hosted inference, identify the source and scope of any provider-reported energy estimate.',
137:'Diagnostic records can retain prompts, source passages and unpublished findings. For self-hosted inference, disclosure depends on who can access the service and its storage. For an external API, the submitted passages also enter the provider’s processing environment. Access to saved traces warrants separate review in either configuration.',
143:'Table 10.1 summarizes the costs documented for the prototype. Inference, storage and document conversion have different cost bases under self-hosted and managed services.',
145:'The available records do not establish a total operating cost. A deployment estimate requires measured usage and the applicable infrastructure, service and licensing rates.',
150:'For self-hosted inference, electricity cost can be estimated from average power in kilowatts, runtime in hours and the electricity tariff. The estimate should state whether it includes idle consumption. For a managed service, use billed usage and the provider’s rates; document storage and conversion charges separately.',
172:'The reported times describe individual development runs. Passage length, model initialization and service load affect latency. A provider comparison would require repeated runs on matched inputs, with the model, provider and deployment conditions recorded for each run.'}.items():write(p[i],t)
for ti,ri,cells in [(5,3,['Inference','Provider adapters','Ollama was used in development. Gemini and Groq adapters support API-based inference.']),(7,3,['Model request','An external API receives the text included in the request. Document permissions and provider handling terms determine whether that disclosure is appropriate.']),(8,1,['Inference service','The recorded self-hosted configuration incurred no per-call API fee. Hosted services may charge for usage.']),(8,2,['Compute and storage','Development used existing resources. Acquisition, depreciation and storage costs were not itemized.']),(8,3,['Electricity','Energy use was not metered during development.']),(8,4,['Document conversion','The development log assumes access to a licensed Word installation for this export path. No incremental license cost was recorded.']),(15,2,['Requirements and feasibility','The prototype accepts document uploads and records limits on context and review.'])]:
 for c,v in zip(d.tables[ti].rows[ri].cells,cells):write(c.paragraphs[0],v)
out=Path('output/FailureForensics - Revised Project Report.docx');d.save(out)
for pp in d.paragraphs:
 if pp.paragraph_format.line_spacing==1.35: pp.paragraph_format.line_spacing=1.29
d.save(out)
