"""Controlled content faults in templated three-stage traces; run with python -m research.diagnosis_benchmark."""
import json
from pathlib import Path
import requests
from src.models.trace_models import Span, Trace
from src.failure.propagation import PropagationAnalyzer
from src.failure.root_cause import RootCauseEngine
from src.models.failure_models import Failure, FailureType

MODEL = "qwen2.5:1.5b"
OUT = Path("research/results/fault_study.jsonl")

def run(i):
    stage = i % 3
    limit = 50 + i
    observed = limit + (1 if i // 3 % 2 else -1) * (2 + i // 6)
    site = f"Station {101+i}"
    source = f"{site} recorded {observed} units. The alert threshold is {limit} units. Alert only above threshold."
    value = observed if stage != 0 else 2 * limit - observed
    alert = (value > limit) ^ (stage == 1)
    summary = alert ^ (stage == 2)
    outputs = [f"{site}: value {value}, threshold {limit}.", "Alert" if alert else "Normal",
               f"{site} {'requires an alert' if summary else 'is within limits'}."]
    prompt = f"""Evaluate three stages against this source: {source}
Extraction: {outputs[0]}
Classification: {outputs[1]}
Summary: {outputs[2]}
Score each independently for factual correctness against the SOURCE, from 0 (incorrect) to 1 (correct). Return JSON with three numeric keys extraction, classification, summary."""
    data = requests.post("http://127.0.0.1:11434/api/generate",json={"model":MODEL,"prompt":prompt,"format":{"type":"object","properties":{n:{"type":"number","minimum":0,"maximum":1} for n in ("extraction","classification","summary")},"required":["extraction","classification","summary"]},"stream":False,"options":{"seed":42,"temperature":0,"num_predict":100}},timeout=180).json()
    judged=json.loads(data["response"])
    names=["extraction","classification","summary"]
    scores=[float(judged[n]) for n in names]
    assert all(0<=v<=1 for v in scores)
    trace=Trace(trace_id=str(i),pipeline_name="controlled")
    trace.spans=[Span(trace_id=str(i),span_id=str(j),step_index=j,step_name=n,judge_score=q,output_data=o) for j,(n,q,o) in enumerate(zip(names,scores,outputs))]
    fails=[s for s in trace.spans if s.judge_score<0.7]
    preds=dict.fromkeys(["first","lowest","rcs","no_decay"])
    if fails:
        s=fails[0]
        f=Failure(failure_id=f"failure-{i}",trace_id=str(i),span_id=s.span_id,step_name=s.step_name,failure_type=FailureType.UNKNOWN)
        analyzer=PropagationAnalyzer()
        analysis=RootCauseEngine().analyze(f,trace,analyzer.analyze(f,trace))
        preds.update(first=s.step_index,lowest=min(fails,key=lambda x:x.judge_score).step_index,rcs=int(analysis.root_span_id))
        def undecayed(s):
            downstream=[analyzer._calculate_propagation_score(s,t,trace)*(1+.1*(t.step_index-s.step_index)) for t in trace.spans if t.step_index>s.step_index]
            return .6*(1-s.judge_score)+.4*max(downstream,default=0)
        preds["no_decay"]=max(fails,key=undecayed).step_index
    return dict(i=i,source=source,outputs=outputs,target=stage,scores=scores,predictions=preds)
if __name__=="__main__":
    done={json.loads(line)["i"] for line in OUT.read_text().splitlines()} if OUT.exists() else set()
    for i in range(48):
        if i not in done:
            for attempt in range(3):
                try:
                    row=run(i)
                    break
                except (ValueError,KeyError,TypeError):
                    if attempt==2:raise
            with OUT.open("a") as file:file.write(json.dumps(row)+"\n")


