from pathlib import Path
import json
from src.feedback.proofreading import proofread
from src.llm.provider import get_llm_provider
from src.evaluation.writing_checks import agreement_issues

def main():
    folder=Path("research/results")
    first=json.loads((folder/"writing_full_sample.json").read_text(encoding="utf8"))["result"]["trace"]["input_data"]
    cases=json.loads(Path("data/datasets/writing_regression_cases.json").read_text())
    # Synthetic repeated-pattern stress test with a complete reference.
    def document(field):
        return "\n\n".join(f"Section {i+1}. "+case[field] for i,case in enumerate(cases*6))
    llm=get_llm_provider(provider_type="ollama",model="qwen2.5:7b-instruct")
    for key,source in [("dfs",first),("controlled",document("input"))]:
        result=proofread(source,llm)
        row=dict(chars=len(source),before=len(agreement_issues(source)),after=len(agreement_issues(result["corrected_text"])),quality=result["quality"],status=result["status"],edits=len(result["edits"]),errors=result["errors"],output=result["corrected_text"])
        if key=="controlled":
            from research.edit_metrics import assess
            row.update(assess({"input":source,"expected":document("expected")},result["corrected_text"]))
        (folder/f"writing_repeat_{key}.json").write_text(json.dumps(row,indent=2),encoding="utf8")
if __name__=="__main__":main()
