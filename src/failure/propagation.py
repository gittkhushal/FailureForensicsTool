"""
Failure propagation analysis.

Provides:
- PropagationAnalyzer: Analyzes failure propagation
- Propagation Score calculation
"""

import logging
from typing import List, Dict, Any, Mapping, Optional, Sequence
import uuid
from datetime import datetime

from src.models.failure_models import Failure, PropagationPath, PropagationAnalysis
from src.models.trace_models import Trace, Span


logger = logging.getLogger(__name__)


class PropagationAnalyzer:
    """Analyzes how failures propagate through pipeline."""
    
    def __init__(self, baseline_scores: Optional[Mapping[str, float]] = None,
                 default_baseline: float = 0.8):
        """Initialize analyzer."""
        self.logger = logging.getLogger(f"{__name__}")
        self.baseline_scores = dict(baseline_scores or {})
        self.default_baseline = float(default_baseline)
    
    def analyze(self, failure: Failure, trace: Trace) -> PropagationAnalysis:
        """
        Analyze failure propagation.
        
        Args:
            failure: Original failure
            trace: Execution trace
            
        Returns:
            Propagation analysis
        """
        analysis = PropagationAnalysis(
            analysis_id=str(uuid.uuid4()),
            failure_id=failure.failure_id,
            trace_id=trace.trace_id,
        )
        
        # Find source span
        source_span = next((s for s in trace.spans if s.span_id == failure.span_id), None)
        if not source_span:
            return analysis
        
        source_index = source_span.step_index
        
        downstream = [span for span in trace.spans if span.step_index > source_index]
        analysis.affected_spans = [span.span_id for span in downstream]
        analysis.overall_propagation_score = self._calculate_propagation_score(
            source_span, downstream, trace
        )

        confidence = self._calculate_judge_confidence(downstream)
        path_factor = self._path_factor(len(downstream))
        total_degradation = sum(self._degradation(span) for span in downstream if span.judge_score is not None)
        analysis.formula_components = {
            "weighted_degradation": total_degradation,
            "path_factor": path_factor,
            "judge_confidence": confidence,
            "uncapped_score": total_degradation * path_factor * confidence,
            "formula": "PS = min(sum(w_i * D_i) * PF * C_J, 1)",
            "default_baseline": self.default_baseline,
        }
        for span in downstream:
            degradation = self._degradation(span)
            if degradation <= 0.0 or span.judge_score is None:
                continue
            distance = span.step_index - source_index
            path_score = min(1.0, degradation * confidence)
            analysis.paths.append(PropagationPath(
                source_span_id=source_span.span_id,
                target_span_id=span.span_id,
                propagation_score=path_score,
                evidence={
                    "baseline": self._baseline(span),
                    "observed": span.judge_score,
                    "degradation": degradation,
                    "distance": distance,
                    "path_factor": path_factor,
                    "judge_confidence": confidence,
                    "aggregate_score": analysis.overall_propagation_score,
                    "formula": "min(sum(w_i D_i) * PF * C_J, 1)",
                },
            ))
        
        self.logger.info(
            f"Propagation analysis: {len(analysis.paths)} paths, "
            f"PS={analysis.overall_propagation_score:.2f}"
        )
        return analysis
    
    def _calculate_propagation_score(
        self,
        source_span: Span,
        target_span: Sequence[Span] | Span,
        trace: Trace,
        baseline_scores: Optional[Mapping[str, float]] = None,
    ) -> float:
        """
        Calculate propagation score between spans.
        
        Args:
            source_span: Source of failure
            target_span: Potentially affected span
            trace: Execution trace
            
        Returns:
            Propagation score (0-1)
        """
        # Preserve the original public helper's single-target behavior while
        # using the aggregate formula when a downstream sequence is supplied.
        targets = [target_span] if isinstance(target_span, Span) else list(target_span)
        if not targets or any(span.judge_score is None for span in targets):
            return 0.0
        baselines = dict(self.baseline_scores)
        baselines.update(baseline_scores or {})
        total_degradation = sum(max(0.0, baselines.get(span.step_name, self.default_baseline) - span.judge_score)
                                for span in targets)
        path_factor = self._path_factor(len(targets))
        confidence = self._calculate_judge_confidence(targets)
        return min(1.0, max(0.0, total_degradation * path_factor * confidence))

    def _baseline(self, span: Span) -> float:
        return float(self.baseline_scores.get(span.step_name, self.default_baseline))

    def _degradation(self, span: Span) -> float:
        if span.judge_score is None:
            return 0.0
        return max(0.0, self._baseline(span) - span.judge_score)

    @staticmethod
    def _path_factor(length: int) -> float:
        return 1.0 + max(0, length - 1) * 0.1

    @staticmethod
    def _calculate_judge_confidence(spans: Sequence[Span]) -> float:
        scored = [span.confidence for span in spans if span.judge_score is not None]
        return sum(scored) / len(scored) if scored else 0.0
    
    def _aggregate_propagation(self, paths: List[PropagationPath]) -> float:
        """
        Aggregate propagation scores across paths.
        
        Args:
            paths: Propagation paths
            
        Returns:
            Overall propagation score
        """
        if not paths:
            return 0.0
        
        scores = [p.propagation_score for p in paths]
        return sum(scores) / len(scores)
