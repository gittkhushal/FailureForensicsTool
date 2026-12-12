# FailureForensics metrics

This file is the canonical description of the formulas currently implemented by
`src/failure/propagation.py` and `src/failure/root_cause.py`.

## Propagation Score

For each downstream target `i`, degradation is:

```text
D_i = max(0, baseline_i - observed_i)
```

The default baseline is `0.8`. The current implementation uses unit weights.
For `L` downstream targets:

```text
PF = 1 + (L - 1) * 0.1
C_J = mean(span.confidence for scored downstream targets)
PS = min((sum(w_i * D_i) * PF * C_J), 1.0)
```

The score is a bounded heuristic for downstream degradation. It does not prove
that the source span caused every downstream failure.

## Root Cause Confidence

For each failing candidate span:

```text
local_severity = 1 - observed_score

RCC = 0.3 * local_severity
    + 0.4 * propagation_impact
    + 0.2 * judge_confidence
    + 0.1 * evidence_strength
```

`judge_confidence` currently uses the span's bounded confidence signal.
`evidence_strength` is a deterministic check for available input, output, and
trace linkage. These are implementation signals, not independent human or
multi-judge agreement measurements.

Candidates are ranked by RCC in descending order. RCC is a heuristic ranking
score and must be evaluated against controlled root-cause benchmarks before it
is described as causal attribution.

## Benchmark protocol

`research/forensics_benchmark.py` builds 48 deterministic known-label cases
across four domains and three fault stages. A seeded, stratified split holds one
case per domain/stage pair out of training (36 train, 12 test). The training
grid checks the failure threshold, PS baseline, RCC signal weights, and whether
reported model confidence or judge score is used as the confidence signal. It
reports held-out top-1/top-3, reciprocal rank, failure precision/recall/F1,
false-positive rate, and PS correlation with downstream degradation. Chosen
settings are reported only; the benchmark does not silently change production
defaults.

The `--live` mode uses the API's mid-pipeline hook to mutate only the selected
step output before downstream execution, then records actual span scores,
outputs, candidate ranking, and healthy controls. The injection identifies the
known root, but it does not provide gold labels for every downstream span.
Therefore downstream flags are reported as unattributed; the live false
positive rate needs independent labels for which control outputs are correct.
The historical JSON field `healthy_span_false_positive_rate` measures the
fraction of unmodified control spans that triggered a flag. A model can make a
real mistake during a control run. Each live comparison also regenerates the
pipeline outputs, so differences include generation variability.

Set `FORENSICS_JUDGE_MODE=source` in the API process environment before startup
to run the experimental source-aware judge. The default is `classic`.
The experimental judge receives bounded excerpts of the original document, upstream input
and proposed output. Stage-specific instructions cover extraction, classification
and summarization. Ollama uses a JSON schema for its review. Developer traces
store the score, issues and explanation by span ID in `metadata.judge_results`.
An invalid review leaves the span unscored and records an evaluation error.

Re-run deterministic calibration with:

```powershell
.\.venv\Scripts\python.exe -m research.forensics_benchmark
```

With the API running, collect actual model evidence with:

```powershell
.\.venv\Scripts\python.exe -m research.forensics_benchmark --live --limit 12
```
