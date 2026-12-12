FAILUREFORENSICSTOOL -- IEEE CONFERENCE PAPER DRAFT

OVERLEAF
1. Create a new Overleaf project using Upload Project and select the supplied ZIP.
   Alternatively, replace the contents of main.tex in your IEEE conference project.
2. Select main.tex as the main document and pdfLaTeX as the compiler.
3. Recompile. References and the TikZ architecture figure are embedded in main.tex;
   no external images or bibliography file are required.
4. Check the rendered pages and your conference's page limit before submission.

AUTHOR DETAILS
Names and order supplied by the user:
Nayan Nagendra, Khushal Nagpure, Om Agarwal, Rajnee Padwal.
Department of Computer Engineering.
The institution spelling is normalized to Vishwakarma Institute of Technology,
Pune, India, consistent with https://www.vit.edu/computer/undergraduate-programme/.
Email addresses are intentionally omitted pending the authors' information.
No funding, acknowledgments, conference name, or publication status is invented.

SCOPE
This is a paper about FailureForensicsTool. The distributed-file-storage report
used to stress proofreading is an evaluation input, not the project being described.
Provider migration remains paused. No application source code was changed.

VERIFICATION
The manuscript retains IEEEtran conference typography and margins.
No pdflatex, latexmk, or tectonic executable was found in this environment.
Consequently, compilation, exact page count, and visual PDF layout have NOT been
verified locally. Use Overleaf to compile and inspect the draft.

EVIDENCE
Fresh focused test run on December 1, 2026:
.venv\Scripts\python.exe -m pytest tests/test_propagation.py tests/test_root_cause.py tests/test_writing_pipeline.py tests/test_docx_editor.py tests/test_storage.py -q
Result: 63 passed, 2 warnings. The warnings concern a Starlette/httpx deprecation
and pytest cache creation. This is a selected test suite, not a full-suite claim.

Saved earlier observations inspected:
research/results/writing_benchmark.json
research/results/writing_full_sample.json
Runner: research/benchmark_writing.py
Dataset: data/datasets/writing_regression_cases.json
These saved model runs were NOT repeated for this draft. The paper states that
the long-document result predates subsequent punctuation and review-retry changes.
Reference checks use substring presence; they do not establish perfect grammar.

Implementation sources checked include:
src/failure/propagation.py
src/failure/root_cause.py
src/evaluation/evaluator.py
src/feedback/adaptive_optimizer.py
src/feedback/regression.py
src/pipeline/writing_pipeline.py
README.md

The paper does not repeat older unverified 184-test totals or the isolated
0.54-to-0.94 repair claim as current experimental evidence. No independent causal
ground-truth evaluation, held-out benchmark, or model-comparison result is claimed.
