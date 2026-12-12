from docx import Document
from pathlib import Path
d=Document('output/FailureForensics - Updated References.docx')
p=d.paragraphs
def write(para,text):
 runs=para.runs
 for r in runs[1:]:r.text=''
 runs[0].text=text
changes={
44:p[44].text.replace('Its performance on local Qwen models requires separate measurement.','Repair quality must be evaluated for the model and document task used in each deployment.'),
47:p[47].text.replace('a local model can detect','a document reviewer can reliably detect'),
97:'Users can review revised text and request a downloadable document. For DOCX input, the editor applies eligible changes within the original file structure. The layout-preserving DOCX-to-PDF export currently requires Microsoft Word on a Windows host. For PDF input, the workflow reviews extracted text. Authors should compare reading order, figures, columns and equations with the source.',
105:'FailureForensicsTool exposes a browser interface through a Python service built with FastAPI and Uvicorn. SQLite stores structured execution records. A provider interface connects the application to a model service. The development evaluation used Qwen2.5 [7] through Ollama. Compute and memory requirements depend on the model, context length and where inference runs.',
107:'End-to-end latency includes parsing, generation, evaluation and any requested repair or document conversion. Performance comparisons should report the model version, document length, number of parts and inference configuration. For hosted inference, network and service latency also contribute to response time.',
112:'Record the model version and inference configuration. For self-hosted runs, record whether model loading is included in the timing.',
113:'For self-hosted inference, measure energy consumption on the inference host. For hosted inference, identify which energy measurements the provider makes available.',
137:'Trace records may contain prompts, source passages and unpublished results. The configured provider determines where model requests are processed. Saved traces remain sensitive regardless of inference location because they can expose intermediate content omitted from the client-facing result.',
143:'The following breakdown identifies cost components for the prototype. The documented development configuration used existing infrastructure and self-hosted inference. Deployment estimates must account for the selected provider, hosting arrangement and export requirements.',
145:'The available records do not establish a total operating cost. A self-hosted estimate requires equipment and energy costs. A hosted estimate requires provider usage and applicable rates. Both estimates should include storage and any export licensing costs.',
150:'For self-hosted inference, electricity cost can be estimated from average power in kilowatts, operating time in hours and the applicable tariff. State which equipment the measurement covers. For a hosted service, use the provider’s billed usage and rates; energy use cannot be inferred from an API charge alone.',
172:'The recorded timings describe individual evaluation runs. They do not establish a deployment-wide response time. A provider comparison requires repeated runs on the same inputs and should report the inference configuration, workload and distribution of end-to-end latency.'}
for i,s in changes.items():write(p[i],s)
for ti,ri,ci,s in [(5,3,1,'Provider adapters for Ollama, Gemini and Groq'),(5,3,2,'Connect model-backed stages to the configured inference service.'),(7,3,1,'With hosted inference, submitted content is transmitted to the configured service. Review its data-handling terms before submitting sensitive material.'),(8,1,0,'Model inference'),(8,1,1,'Self-hosted development runs incurred no per-call API fee. Hosted charges depend on provider and usage.'),(8,2,0,'Compute and storage'),(8,2,1,'Existing infrastructure was used during development. Acquisition, depreciation and storage costs were not measured.'),(8,4,0,'Layout-preserving DOCX export'),(8,4,1,'This conversion path uses Microsoft Word. Any incremental licensing cost depends on the deployment.'),(15,2,1,'The prototype accepts uploaded documents and records limits on context length and review coverage.')]:
 write(d.tables[ti].cell(ri,ci).paragraphs[0],s)
d.save('output/FailureForensics - Revised Project Report.docx')
for para in d.paragraphs:
 sp=para.paragraph_format.line_spacing
 if isinstance(sp,float) and sp>1.30:para.paragraph_format.line_spacing=1.29
d.save('output/FailureForensics - Revised Project Report.docx')
