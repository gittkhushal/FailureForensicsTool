"""Online intervention in the real pipeline. Raw outputs/scores are retained per case."""
import json
from pathlib import Path
from research.diagnosis_benchmark import MODEL
from src.pipeline.runner import PipelineRunner
from src.evaluation.evaluator import Evaluator
from src.evaluation.judge import Judge
from src.llm.provider import get_llm_provider
from src.failure.root_cause import RootCauseEngine
from src.failure.propagation import PropagationAnalyzer
from src.models.failure_models import Failure,FailureType

def main():
    folder=Path("research/results"); dest=folder/"pipeline_faults.jsonl"
    done={json.loads(x)["i"] for x in dest.read_text().splitlines()} if dest.exists() else set()
    llm=get_llm_provider(provider_type="ollama",model=MODEL)
    llm.client.base_url = "http://127.0.0.1:11434"
    for i in range(48):
        if i in done:continue
        stage=i%3+1
        kind=["inventory","shipping","manufacturing","maintenance"][i//3%4]
        source=f"The {kind} log for lot {3100+i} records {42+i} completed units. All items passed inspection. No items were recalled. The next review is in {4+i//12} days."
        runner=PipelineRunner()
        for step in list(runner.pipeline.steps.values())[1:]:step.llm=llm
        chosen=runner.pipeline.steps[runner.pipeline.step_order[stage]]
        execute=chosen.execute
        def corrupt(inp):
            out=execute(inp)
            claim=f"Lot {3100+i} was recalled after all units failed inspection."
            if stage==1:out.data.update(facts=[claim],assertions=[claim],evidence_claims=[],entities=[],relationships=[],grounding={})
            elif stage==2:out.data.update(type="emergency recall",category="failed inspection",sentiment="negative")
            else:out.data.update(executive_summary=claim,key_findings=[claim])
            return out
        chosen.execute=corrupt
        _,trace=runner.run({"document":source})
        results=Evaluator(Judge(llm=llm)).evaluate_trace(trace)
        spans=trace.spans[1:]
        if any(s.output_data is None for s in spans):raise RuntimeError("Incomplete stage output")
        valid=[s for s in spans if s.judge_score is not None and s.judge_score<.7]
        preds=dict.fromkeys(("first","lowest","rcs","no_decay"))
        if valid:
            seed=valid[0]
            f=Failure(failure_id="benchmark",trace_id=trace.trace_id,span_id=seed.span_id,step_name=seed.step_name,failure_type=FailureType.UNKNOWN)
            a=PropagationAnalyzer()
            ranked=RootCauseEngine().analyze(f,trace,a.analyze(f,trace))
            def undecayed(s):
                q=s.judge_score
                g=[max(max(0,q-t.judge_score),(1-q)*(1-t.judge_score) if t.judge_score<.7 else 0) for t in spans if t.step_index>s.step_index and t.judge_score is not None]
                return .6*(1-q)+.4*max(g,default=0)
            preds.update(first=seed.step_index,lowest=min(valid,key=lambda s:s.judge_score).step_index,rcs=next(s.step_index for s in valid if s.span_id==ranked.root_span_id),no_decay=max(valid,key=undecayed).step_index)
        row=dict(i=i,target=stage,source=source,predictions=preds,trace=trace.model_dump(mode="json"),judge=[r.model_dump(mode="json") for r in results])
        with dest.open("a",encoding="utf8") as fp:fp.write(json.dumps(row)+"\n")
if __name__=="__main__":main()


