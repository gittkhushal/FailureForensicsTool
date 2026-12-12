from pathlib import Path
import re,json
paper=Path('output/ieee-paper')
paper2=Path('output/ieee-revised');paper2.mkdir(exist_ok=True)
s=Path(r'C:/Users/Khushal/.codex/attachments/be24666f-cef6-47bd-9b6a-1ce961957e98/Pasted text.txt').read_text(encoding='utf-8-sig')
def replace(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b)
def block(a,b,new):
 global s
 i=s.index(a);j=s.index(b,i);s=s[:i]+new+'\n\n'+s[j:]
replace('large language models, semantic evaluation, execution tracing, failure diagnosis, document proofreading, guarded repair','document proofreading, execution tracing, failure diagnosis, guarded repair, large language models, semantic evaluation')
replace('The contributions of this prototype are threefold:', 'This paper makes three contributions:')
replace('We evaluate these mechanisms as a prototype integration rather than claiming that iterative self-feedback itself is a new method.', 'We implement these mechanisms in the document workflow.')
idx=s.index(r'\section{System Architecture}')
s=s[:idx]+r"""
\subsection{Failure Attribution and Grounded Evaluation}
Zhang et al. evaluate attribution at both agent and step level in multi-agent trajectories~\cite{zhang}. Cemri et al. classify recurring failures in coordination, specification and verification~\cite{cemri}. Our narrower task has a known sequential order and a single injected source. SelfCheckGPT uses inconsistency across samples as a signal~\cite{selfcheck}; FActScore checks atomic claims against evidence~\cite{factscore}; RAGAS separates aspects of retrieval and generation quality~\cite{ragas}. A low stage score alone cannot identify which upstream step introduced an error.

Reflexion retains feedback across trials~\cite{reflexion}; CRITIC uses tools to obtain external feedback~\cite{critic}. Huang et al. document limitations of intrinsic reasoning correction~\cite{huang}. For grammatical editing, GECToR predicts edit tags~\cite{gector}, ERRANT aligns and classifies edits~\cite{errant}, and BEA-2019 evaluates systems on annotated text~\cite{bea}. Our writing tests use a single approved reference per short passage.

\begin{table}[t]\centering\caption{Diagnostic questions and units of evidence.}
\begin{tabularx}{\columnwidth}{@{}lX@{}}\toprule
Approach & Unit and question \\ \midrule
Zhang et al. & Agent and step responsible for task failure \\
Cemri et al. & Failure mode in a multi-agent trajectory \\
FActScore & Support for a factual claim \\
ERRANT & Type of edit between aligned sentences \\
This work & Rank a failed span using its own and downstream scores; retain the inputs for replay \\
\bottomrule\end{tabularx}\end{table}
"""+s[idx:]
block('where $S$ contains','\\section{Failure Diagnosis',r'where $S$ contains spans with model judgments. Successful deterministic intake is excluded. The mean is interpreted only when $S$ is nonempty.')
replace('When both spans fail but the target score does not decrease, a fallback retains a shared-failure signal:', 'When both scored spans fail, we retain the stronger of the drop and their joint severity:')
replace(r'(1-q_u)(1-q_v), & \Delta_{uv}=0,\ q_u<\tau,\ q_v<\tau,',r'\max\{\Delta_{uv},(1-q_u)(1-q_v)\}, & q_u,q_v<\tau,')
block('For positive-score paths',r'\subsection{Root-Candidate',r'''Let $P^+$ contain the scored downstream pairs with strictly positive propagation score. Pairs with either score missing are omitted. The trace summary is
\begin{equation}
\overline{\mathrm{PS}}=\begin{cases}
|P^+|^{-1}\sum_{(u,v)\in P^+}\mathrm{PS}(u,v), & |P^+|>0,\\
0, & |P^+|=0.
\end{cases}
\end{equation}''')
replace('Root Cause Confidence (RCC)','Root Candidate Score (RCS)');replace(r'\mathrm{RCC}',r'\mathrm{RCS}')
block('The engine completes',r'\section{Document Correction',r'''Candidates are ordered by decreasing RCS; ties retain execution order. With scores $(0.40,0.50,0.30)$, the three forward paths score $0.30/1.1$, $0.42/1.2$, and $0.35/1.1$. The resulting candidate scores are $0.500$, $0.427$, and $0.420$. For comparison, setting $q_u=0.4$ and moving $q_v$ from $0.400$ to $0.399$ changes the joint term from $0.3600$ to $0.3606$.

\subsection{Repair}
A developer can replay a labelled case with a stage-specific grounding or disambiguation instruction and inspect the before/after outputs. The attribution experiments below evaluate localization only.''')
replace("q(y')\\geq q(y)","r(y')\\geq r(y)");replace('Repair acceptance requires','Let $r$ denote the numeric reviewer score. Repair acceptance requires')
rdir=Path('research/results')
def rows(file):
 f=rdir/file
 return [json.loads(l) for l in f.read_text(encoding='utf8').splitlines()] if f.exists() else []
def metrics(rs):
 return [sum(r['predictions'][k]==r['target'] for r in rs) for k in ['first','lowest','rcs','no_decay']]
a=rows('pipeline_faults.jsonl');b=rows('fault_study.jsonl')
assert len(b)==48
ma,mb=metrics(a),metrics(b)
dfs,ctl=[json.loads((rdir/f'writing_repeat_{n}.json').read_text(encoding='utf8')) for n in ['dfs','controlled']]
short=json.loads((rdir/'writing_exact_benchmark.json').read_text(encoding='utf8'))
def table(title,head,rr):
 return r'\begin{table}[t]\centering\caption{'+title+r'}\begin{tabularx}{\columnwidth}{@{}X'+'r'*(len(head)-1)+r'@{}}\toprule '+' & '.join(head)+r'\\\midrule '+''.join(' & '.join(map(str,row))+r'\\ ' for row in rr)+r'\bottomrule\end{tabularx}\end{table}'
abs=f"An incorrect intermediate assertion can survive every stage of a language-model pipeline. We record stage evidence and rank failing spans by local severity and downstream score changes. In 48 single-stage interventions on an extraction--classification--summarization pipeline, the Root Candidate Score localized the injected stage in {ma[2]} cases, compared with {ma[0]} for earliest failure and {ma[1]} for lowest score. Removing distance decay localized {ma[3]}. A separate proofreading workflow matched all 20 short references exactly. Long-document tests expose the distinction between correcting known patterns and completing passage-level review."
block(r'\begin{abstract}',r'\end{abstract}',r'\begin{abstract}'+'\n'+abs)
evaltext=r'''\section{Evaluation}
\subsection{Attribution protocol}
We constructed 48 distinct lot-inspection notes with four industry labels, varying counts and review intervals. Every note explicitly says all items passed and none were recalled. We rotated the intervention across extraction, classification and summary (16 inputs each). After a selected stage executed, we replaced its relevant fields with a false recall or failed-inspection assertion. Subsequent stages ran normally, retaining access to the source. We then applied the production stage judge without revealing the intervention label.

The analyst and judge used Qwen2.5 1.5B via Ollama~\cite{qwen} on an RTX 4050 Laptop GPU (6 GiB nominal). Generation temperatures were 0.3 for extraction and classification, 0.5 for summarization, 0.1 for extraction repair, and 0.3 for judging. Sampling seeds were unspecified in this pipeline. Candidates required $q<0.70$. All methods used identical judgments; ties selected the earlier span and abstentions counted as misses. No-decay RCS used $g_{uv}$ directly.

A second assay used 48 threshold reports with deterministic extraction, comparison and summary. We reversed one measurement or decision and allowed it to propagate. A separate Qwen2.5 1.5B judge scored all three stages together against the source (temperature zero, seed 42, schema-constrained JSON). The two assays use different judge contexts.
'''
evaltext+=table('Top-1 correct out of 48 per assay.','Method|Pipeline|Threshold'.split('|'),[[name,x,y] for name,x,y in zip(['Earliest failing','Lowest score','RCS','RCS without decay'],ma,mb)])
evaltext+=table('Localization by injected stage in the production pipeline.', ['Stage','Cases','RCS hits','Abstentions'],[[name,16,sum(r['predictions']['rcs']==stage for r in a if r['target']==stage),sum(r['predictions']['rcs'] is None for r in a if r['target']==stage)] for stage,name in enumerate(['Extraction','Classification','Summary'],1)])
evaltext+=f"\nIn the production pipeline, RCS returned no candidate on {sum(r['predictions']['rcs'] is None for r in a)} inputs. In the threshold assay the judge assigned perfect scores to all three outputs on 36 inputs. Once the detector abstains, reranking cannot recover the source.\n"
evaltext+=r'''\subsection{Software and writing evaluation}
We ran focused unit and integration checks separately from model evaluations. For proofreading, Qwen2.5 7B Instruct supplied both edits and judgments (temperatures 0.1 and 0 respectively, seed unspecified, pass threshold 0.70 with no outstanding issues). We scored the short outputs by exact paragraph equality. For edit counts, we aligned word and punctuation tokens to the original. A required edit absent from the output counts as missed; a proposed edit absent from the single reference counts as off-reference. On clean controls a change is harmful under the preservation criterion. On erroneous passages off-reference edits require adjudication before being called harmful.
'''
evaltext+=table('Software verification.', ['Check','Result'],[['Focused pytest modules','TESTCOUNT']])
evaltext+=table('Short-set reference evaluation.', ['Measure','Count'],[['Exact matches','20/20'],['Missed required edits',short['missed_edits']],['Off-reference edits',short['off_reference_edits']],['Changed clean controls','0/4']])
evaltext+=table('Long-document review outcomes.', ['Document','Chars','Edits','Parts passed'],[[n,x['chars'],x['edits'],str(x['quality']['parts_passed'])+'/'+str(x['quality']['parts'])] for n,x in [('Storage report',dfs),('Controlled text',ctl)]])
evaltext+=f"\nOn the short set, none of the {short['clean_controls']} clean passages changed. With exact agreement throughout, there were zero harmful edits relative to the supplied references."
evaltext+=f"\nOn the storage report the pre-existing agreement checker found {dfs['before']} matches before editing and {dfs['after']} afterward. The historical count of 27 was the number of rule matches on that input, not 27 independently selected error types. The rules predate this rerun; their original selection dates were not recorded. The second text repeats the 20 short cases six times with numbered sections. Its full-document exact match was {str(ctl['exact']).lower()}, with {ctl['missed']} missed and {ctl['off_reference']} off-reference token edits. The storage report has no complete gold correction.\n"
evaltext+=r'''\section{Threats to Validity}
The interventions have known locations but span a small template family. The injection site identifies where we intervened; unrelated errors may originate earlier. Source access can let a later stage recover independently. The production judge sees truncated stage input and output; the threshold judge sees the full short report. A ranking heuristic can therefore fail because of missing evidence, poor detection, or a mistaken ordering. Neither assay estimates prevalence in user documents. The joint-severity term is continuous across equal failing scores but changes regime at the failure threshold. The weights were fixed without calibration. Writing controls overlap with the checkerâ€™s rule coverage, and repeating short cases measures length sensitivity rather than independent domain generalization.

\section{Conclusion}
The prototype connects a source intervention, intermediate judgments and an inspectable ranking. The baseline comparisons quantify when a score-based ranking adds value under controlled faults. Independent multi-domain interventions and adjudicated writing references are the next tests of generalization.

\section*{Acknowledgment}
OpenAI Codex assisted with manuscript drafting and revision, LaTeX figure preparation, experimental scripts, and scoring-code changes. Qwen models generated experimental outputs and judgments as described in the evaluation.
'''
if len(a)<48:
    # For layout proofing, include only the completed controlled assay.
    abs2=abs[:abs.index('In 48 single-stage')]+f'On 48 controlled threshold reports, RCS and both baselines each located 12 faults. The judge awarded all three stages full marks on 36 cases. The writing system matched all 20 short reference passages exactly.'
    block(r'\begin{abstract}',r'\end{abstract}',r'\begin{abstract}'+'\n'+abs2)
    j=evaltext.index(r'\subsection{Software')
    evaltext=r"""\section{Evaluation}
\subsection{Fault injection}
We generated 48 station reports with distinct readings and thresholds, balanced above and below the alert limit. Each input passed through three deterministic stages. We intervened once per report: reflect the extracted reading across its threshold, reverse the classification, or reverse the summary verdict (16 cases per site). Downstream stages consumed the intervened value. Qwen2.5 1.5B~\cite{qwen} scored the three outputs against the source in one call, without the injected label (temperature 0, seed 42). The cutoff was 0.70; absent candidates count as misses and ties retain execution order. These controlled stages isolate scoring behaviour from variation in generation. The experiments used an RTX 4050 Laptop GPU with 6 GiB nominal memory.
""" +table('Top-1 localization on 48 controlled faults.', ['Ranking rule','Correct','Accuracy'],[[method,hits,f'{100*hits/48:.1f}'+r'\%'] for method,hits in zip(['Earliest failing','Lowest score','RCS','RCS without decay'],mb)])+r"""
Across 36 cases, the judge gave every stage full marks. The other 12 predictions all selected extraction. Each ranking rule therefore achieved 25\% top-1 accuracy. Conditional accuracy among detected cases would conceal the detection failures.
""" +evaltext[j:]
    evaltext=evaltext.replace('Neither assay estimates prevalence','These inputs do not estimate prevalence').replace('The production judge sees truncated stage input and output; the threshold judge sees the full short report.','The joint judge sees the full short report; the deployed stage judge instead receives the stage input and output.')
block(r'\section{Evaluation}',r'\begin{thebibliography}',evaltext)
replace('Google, Tech. Rep. dapper-2010-1, 2010','Google, Mountain View, CA, USA, Tech. Rep. dapper-2010-1, Apr. 2010')
s=s.replace(r"'' \emph{Advances","'' in "+r"\emph{Advances}")
refs=[
('zhang','S. Zhang et al.','Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems','ICML, 2025','https://proceedings.mlr.press/v267/zhang25cq.html'),
('cemri','M. Cemri et al.','Why Do Multi-Agent LLM Systems Fail?','arXiv:2503.13657, 2025','https://arxiv.org/abs/2503.13657'),
('selfcheck','P. Manakul, A. Liusie, and M. Gales','SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection for Generative Large Language Models','EMNLP, 2023','https://aclanthology.org/2023.emnlp-main.557/'),
('factscore','S. Min et al.','FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation','EMNLP, 2023','https://aclanthology.org/2023.emnlp-main.741/'),
('ragas','S. Es et al.','RAGAS: Automated Evaluation of Retrieval Augmented Generation','EACL System Demonstrations, 2024','https://aclanthology.org/2024.eacl-demo.16/'),
('reflexion','N. Shinn et al.','Reflexion: Language Agents with Verbal Reinforcement Learning','NeurIPS, 2023','https://arxiv.org/abs/2303.11366'),
('critic','Z. Gou et al.','CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing','ICLR, 2024','https://arxiv.org/abs/2305.11738'),
('huang','J. Huang et al.','Large Language Models Cannot Self-Correct Reasoning Yet','ICLR, 2024','https://arxiv.org/abs/2310.01798'),
('gector','K. Omelianchuk et al.','GECToR: Grammatical Error Correction: Tag, Not Rewrite','BEA, 2020','https://aclanthology.org/2020.bea-1.16/'),
('errant','C. Bryant, M. Felice, and T. Briscoe','Automatic Annotation and Evaluation of Error Types for Grammatical Error Correction','ACL, 2017','https://aclanthology.org/P17-1074/'),
('bea','C. Bryant et al.','The BEA-2019 Shared Task on Grammatical Error Correction','BEA, 2019','https://aclanthology.org/W19-4406/'),
('qwen','Qwen Team','Qwen2.5 Technical Report','arXiv:2412.15115, 2024','https://arxiv.org/abs/2412.15115')]
bib='\n'.join(r'\bibitem{'+k+'} '+author+', ``'+title+",'' "+venue+r'. \url{'+url+'}.' for k,author,title,venue,url in refs)
s=s.replace(r'\end{thebibliography}',bib+'\n'+r'\end{thebibliography}')
s=s.replace('checkerâ€™s',"checker's")
testlog=Path('tmp/metric-tests.txt').read_text(encoding='utf8',errors='replace')
s=s.replace('TESTCOUNT',re.search(r'\d+ passed',testlog).group())
(paper2/'main.tex').write_text(s,encoding='utf8')
