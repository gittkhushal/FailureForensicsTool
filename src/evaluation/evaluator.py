"""
Evaluation orchestrator for pipeline execution.

Provides:
- Evaluator: Manages evaluation of traces
"""

import logging
from typing import List, Any

from src.models.trace_models import Trace, Span
from src.models.evaluation_models import JudgeResult
from src.evaluation.judge import Judge
from src.evaluation.grounding import audit_step_output


logger = logging.getLogger(__name__)


class Evaluator:
    """Orchestrates evaluation of pipeline traces."""
    
    def __init__(self, judge: Judge = None):
        """
        Initialize evaluator.
        
        Args:
            judge: Judge instance (creates new if None)
        """
        self.judge = judge or Judge()
        self.logger = logging.getLogger(f"{__name__}")
    
    def evaluate_trace(self, trace: Trace) -> List[JudgeResult]:
        """
        Evaluate all steps in a trace.
        
        Args:
            trace: Trace to evaluate
            
        Returns:
            List of evaluation results
        """
        results = []
        source = trace.input_data
        if isinstance(source, dict):
            source = next((source.get(k) for k in ("document", "text", "raw_text", "input", "content")
                           if isinstance(source.get(k), str) and source[k].strip()), "")
        if not source:
            intake = next((s.output_data for s in trace.spans if s.step_name == "intake"), None)
            source = intake.get("document", "") if isinstance(intake, dict) else ""
        trace.metadata.pop("evaluation_errors", None)
        trace.metadata["judge_results"] = {}
        
        for span in trace.spans:
            span.judge_score = None
            try:
                # Deterministic intake step succeeds without needing heavy LLM judging
                if span.step_name.lower() == "intake" and not span.error:
                    span.judge_score = 1.0
                    res = JudgeResult(
                        span_id=span.span_id,
                        step_name=span.step_name,
                        overall_score=1.0,
                        passed=True,
                        reasoning="Deterministic input normalization succeeded without errors.",
                    )
                    results.append(res)
                    continue
                    
                result = self.judge.evaluate(
                    step_name=span.step_name,
                    step_type=span.step_name,
                    input_data=span.input_data,
                    output_data=span.output_data,
                    context=source if isinstance(source, str) else "",
                )
                result.span_id = span.span_id
                results.append(result)
                trace.metadata["judge_results"][span.span_id] = result.model_dump(mode="json")
                
                # A judge/provider outage is not a semantic score of zero.
                # Preserve it as diagnostic metadata for FailureDetector while
                # leaving judge_score unset so it cannot distort PS/RCS.
                if result.evaluation_error:
                    trace.metadata.setdefault("evaluation_errors", []).append({
                        "span_id": span.span_id,
                        "step_name": span.step_name,
                        "error": result.evaluation_error,
                    })
                    continue

                source_audit = audit_step_output(span.step_name, span.output_data, source if isinstance(source, str) else "")
                if source_audit["checked"]:
                    trace.metadata.setdefault("source_audits", {})[span.span_id] = source_audit
                    rate = source_audit["verification_rate"]
                    result.criteria_scores["source_grounding"] = rate
                    if any(any(item.get(key) for key in (
                        "attribution_conflict", "status_conflict", "period_conflict",
                        "numeric_conflict", "negation_conflict", "escalation_conflict",
                        "financial_direction_conflict"))
                           for item in source_audit["unsupported"]):
                        result.overall_score = min(result.overall_score, 0.4)
                        result.issues.append(
                            "Source audit found a contradiction or unsupported escalation."
                        )
                        result.passed = False

                trace.metadata["judge_results"][span.span_id] = result.model_dump(mode="json")
                span.judge_score = result.overall_score
                
            except Exception as e:
                self.logger.error(f"Failed to evaluate span {span.span_id}: {e}")
                continue
        
        trace.final_score = round(self.get_overall_score(trace), 2)
        self.logger.info(f"Evaluated {len(results)} spans in trace {trace.trace_id} (final_score={trace.final_score})")
        return results
    
    def get_overall_score(self, trace: Trace) -> float:
        """
        Get overall trace quality score.
        
        Args:
            trace: Trace to score
            
        Returns:
            Overall quality score (0-1)
        """
        if not trace.spans:
            return 1.0
        
        scores = [
            span.judge_score for span in trace.spans 
            if span.judge_score is not None and (span.step_name.lower() != "intake" or span.error)
        ]
        
        if not scores:
            return 1.0
        
        return sum(scores) / len(scores)
