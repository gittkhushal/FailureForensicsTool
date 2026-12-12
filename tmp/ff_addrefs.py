from docx import Document
from pathlib import Path
from docx.shared import Pt
from copy import deepcopy
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.opc.constants import RELATIONSHIP_TYPE as RT
base=Path('output/FailureForensics - Print Layout.docx');d=Document(base)
def find(t):return next(p for p in d.paragraphs if p.text.startswith(t))
def append(t,s):find(t).add_run(' '+s)
append('A score of exactly','SelfCheckGPT [5] offers another signal for investigation: disagreement across sampled responses. FActScore [6] instead breaks a generation into individual claims and checks their support. In the financial example, that distinction lets a reviewer check revenue growth separately from profitability.')
append('The development system runs','The Qwen2.5 technical report [7] documents the model family used in the local setup.')
append('The long-document analysis helper','Liu et al. [8] found that the position of relevant information affected performance on long-context retrieval tasks. Varying the position of a qualifying sentence would provide a useful stress test for this pipeline.')
append('The stored results support','ERRANT [9] extracts and classifies edits between original and corrected sentences. The BEA-2019 shared task [10] uses that framework to evaluate grammar correction. Both provide a basis for reporting which error types the proofreader fixes or misses.')
refs=[
('P. Manakul, A. Liusie, and M. Gales, “SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection for Generative Large Language Models,” EMNLP, 2023.','10.18653/v1/2023.emnlp-main.557'),
('S. Min et al., “FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation,” EMNLP, 2023.','10.18653/v1/2023.emnlp-main.741'),
('Qwen Team, “Qwen2.5 Technical Report,” arXiv, 2024.','10.48550/arXiv.2412.15115'),
('N. F. Liu et al., “Lost in the Middle: How Language Models Use Long Contexts,” Transactions of the Association for Computational Linguistics, vol. 12, 2024.','10.1162/tacl_a_00638'),
('C. Bryant, M. Felice, and T. Briscoe, “Automatic Annotation and Evaluation of Error Types for Grammatical Error Correction,” ACL, 2017.','10.18653/v1/P17-1074'),
('C. Bryant, M. Felice, Ø. E. Andersen, and T. Briscoe, “The BEA-2019 Shared Task on Grammatical Error Correction,” Workshop on Innovative Use of NLP for Building Educational Applications, 2019.','10.18653/v1/W19-4406')]
p=find('[4]');model=deepcopy(p._p)
for i,(cite,doi) in enumerate(refs,5):
 el=deepcopy(model);p._p.addnext(el);p=Paragraph(el,d);p.clear();p.add_run(f'[{i}] {cite} ');rr=p.add_run('doi:'+doi);link=OxmlElement('w:hyperlink');link.set(qn('r:id'),d.part.relate_to('https://doi.org/'+doi,RT.HYPERLINK,is_external=True));link.append(rr._r);el.append(link)
for i in range(1,11):
 p=find(f'[{i}]');p.paragraph_format.line_spacing=1.05;p.paragraph_format.space_after=Pt(4);p.paragraph_format.keep_together=True
d.save('output/FailureForensics - Updated References.docx')
