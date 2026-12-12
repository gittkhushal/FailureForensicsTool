"""
Root cause analysis and identification.

Provides:
- RootCauseEngine: Identifies root causes
- Root Candidate Score calculation
"""

import logging
from typing import Optional, List
import uuid
from datetime import datetime

from src.models.failure_models import (
    Failure, 
    FailureType,
    RootCauseAnalysis, 
    PropagationAnalysis,
    RootCauseCandidate
)
from src.models.trace_models import Trace, Span
from src.failure.propagation import PropagationAnalyzer


logger = logging.getLogger(__name__)


class RootCauseEngine:
    """Identifies root causes and calculates Root Candidate Score."""
    
    def __init__(self, threshold=0.7, analyzer=None, weights=(0.3, 0.4, 0.2, 0.1)):
        """Initialize engine."""
        self.logger = logging.getLogger(f"{__name__}")
        self.threshold = threshold
        self.analyzer = analyzer or PropagationAnalyzer()
        self.weights = weights
    
    def analyze(
        self,
        failure: Failure,
        trace: Trace,
        propagation_analysis: PropagationAnalysis,
    ) -> RootCauseAnalysis:
        """
        Perform root cause analysis.
        
        Args:
            failure: Detected failure
            trace: Execution trace
            propagation_analysis: Propagation analysis for same failure
            
        Returns:
            Root cause analysis
        """
        analysis = RootCauseAnalysis(
            analysis_id=str(uuid.uuid4()),
            trace_id=trace.trace_id,
            failure_id=failure.failure_id,
            root_span_id=failure.span_id,
            root_step_name=failure.step_name,
        )
        
        # A propagation analysis is normally seeded from one detected failure.  RCS
        # must nevertheless evaluate cascade impact for *each* failing candidate.
        complete_propagation = self._complete_propagation(trace, propagation_analysis)
        candidates = self._find_candidates(failure, trace, complete_propagation)
        analysis.candidate_root_causes = candidates
        
        if not candidates:
            analysis.root_cause_confidence = 0.0
            analysis.reasoning = "No candidates found"
            return analysis
        
        # Select best candidate
        best = candidates[0]
        analysis.root_span_id = best.span_id
        analysis.root_step_name = best.step_name
        analysis.root_cause_confidence = best.confidence
        analysis.reasoning = best.reasoning
        analysis.evidence = {
            "local_severity": best.local_severity,
            "downstream_impact": best.downstream_impact,
            "judge_confidence": best.judge_confidence,
            "evidence_strength": best.evidence_strength,
            "downstream_evidence": best.downstream_evidence,
            "ranking_score": best.ranking_score,
            "ranking_formula": "ranking_score = 0.9 * RCC + 0.1 * downstream_evidence",
            "formula": "RCC = " + " + ".join(f"{w}*{name}" for w, name in
                                              zip(self.weights, ("S_L", "P_I", "C_J", "E_S"))),
        }
        
        self.logger.info(
            f"Root cause identified: {analysis.root_step_name}, "
            f"RCS={analysis.root_cause_confidence:.2f}"
        )
        return analysis

    def _complete_propagation(
        self, trace: Trace, seed_analysis: PropagationAnalysis
    ) -> PropagationAnalysis:
        """Merge propagation paths originating from every failed span."""
        merged = seed_analysis.model_copy(deep=True)
        known = {(p.source_span_id, p.target_span_id) for p in merged.paths}
        analyzer = self.analyzer
        for span in trace.spans:
            if span.judge_score is None or span.judge_score >= self.threshold:
                continue
            synthetic_failure = Failure(
                failure_id=f"rcc-{span.span_id}", trace_id=trace.trace_id,
                span_id=span.span_id, step_name=span.step_name,
                failure_type=FailureType.UNKNOWN,
            )
            analysis = analyzer.analyze(synthetic_failure, trace)
            for path in analysis.paths:
                key = (path.source_span_id, path.target_span_id)
                if key not in known:
                    merged.paths.append(path)
                    known.add(key)
        return merged
    
    def _find_candidates(
        self,
        failure: Failure,
        trace: Trace,
        propagation_analysis: PropagationAnalysis,
    ) -> List[RootCauseCandidate]:
        """
        Find candidate root causes.
        
        Args:
            failure: Detected failure
            trace: Execution trace
            propagation_analysis: Propagation analysis
            
        Returns:
            Ranked list of candidates with confidence
        """
        candidates = []
        
        # Consider all failed spans before final output
        for span in trace.spans:
            if span.judge_score is not None and span.judge_score < self.threshold:
                # Calculate local severity and downstream impact
                local_severity = 1.0 - span.judge_score
                downstream_impact = self._get_downstream_impact(span, propagation_analysis)
                
                judge_confidence = self._calculate_judge_confidence(span)
                evidence_strength = self._calculate_evidence_strength(span, trace)
                downstream_evidence = self._downstream_evidence(span, trace)
                # Original four-signal Root Cause Confidence model.
                rcc = self._calculate_rcc(local_severity, downstream_impact,
                                          judge_confidence, evidence_strength)
                
                candidate = RootCauseCandidate(
                    span_id=span.span_id,
                    step_name=span.step_name,
                    confidence=rcc,
                    local_severity=local_severity,
                    downstream_impact=downstream_impact,
                    judge_confidence=judge_confidence,
                    evidence_strength=evidence_strength,
                    downstream_evidence=downstream_evidence,
                    ranking_score=0.9 * rcc + 0.1 * downstream_evidence,
                    reasoning=f"Candidate: {span.step_name} (score={span.judge_score:.2f}, RCC={rcc:.2f}, downstream evidence={downstream_evidence:.2f})"
                )
                candidates.append(candidate)
        
        # Sort by confidence (descending)
        candidates.sort(key=lambda x: x.ranking_score, reverse=True)
        return candidates

    @staticmethod
    def _downstream_evidence(source: Span, trace: Trace) -> float:
        """Score whether source claims are visibly repeated by later outputs."""
        def terms(value):
            if isinstance(value, dict):
                return set().union(*(terms(item) for item in value.values())) if value else set()
            if isinstance(value, (list, tuple)):
                return set().union(*(terms(item) for item in value)) if value else set()
            if isinstance(value, str):
                import re
                return {word for word in re.findall(r"[a-z0-9]{4,}", value.lower())
                        if word not in {"that", "this", "with", "from", "have", "were", "their"}}
            return set()

        claims = terms(source.output_data)
        if not claims:
            return 0.0
        downstream_scores = []
        for target in trace.spans:
            if target.step_index <= source.step_index:
                continue
            output = terms(target.output_data)
            if output:
                downstream_scores.append(len(claims & output) / len(claims))
        return max(downstream_scores, default=0.0)
    
    def _calculate_rcc(
        self,
        local_severity: Any,
        downstream_impact: Any = 0.0,
        trace: Optional[Trace] = None,
        propagation_analysis: Optional[PropagationAnalysis] = None,
        judge_confidence: Optional[float] = None,
        evidence_strength: Optional[float] = None,
    ) -> float:
        """
        Calculate Root Candidate Score.
        
        Supports both signatures:
        - _calculate_rcc(local_severity: float, downstream_impact: float)
        - _calculate_rcc(span: Span, failure: Failure, trace: Trace, propagation_analysis: PropagationAnalysis)
        
        Args:
            local_severity: Local severity float or Span instance
            downstream_impact: Downstream impact float or Failure instance
            trace: Trace instance (if passing objects)
            propagation_analysis: PropagationAnalysis instance (if passing objects)
            
        Returns:
            RCS (0-1)
        """
        # If called with (span, failure, trace, propagation_analysis)
        if isinstance(local_severity, Span):
            span = local_severity
            prop = propagation_analysis if propagation_analysis is not None else (
                downstream_impact if isinstance(downstream_impact, PropagationAnalysis) else None
            )
            if span.judge_score is None:
                return 0.0
            local_sev = 1.0 - span.judge_score
            downstream_imp = 0.0
            if prop and isinstance(prop, PropagationAnalysis):
                downstream_imp = self._get_downstream_impact(span, prop)
            return self._calculate_rcc(
                local_sev,
                downstream_imp,
                judge_confidence=self._calculate_judge_confidence(span),
                evidence_strength=self._calculate_evidence_strength(span, trace),
            )

        # Also accept the documented scalar form
        # _calculate_rcc(local, propagation, judge_confidence, evidence_strength).
        if isinstance(trace, (int, float)) and isinstance(propagation_analysis, (int, float)):
            judge_confidence = float(trace)
            evidence_strength = float(propagation_analysis)
            
        # Original proposed model: 30% local severity, 40% propagation,
        # 20% judge confidence, and 10% evidence strength.
        rcc = (
            self.weights[0] * float(local_severity)
            + self.weights[1] * float(downstream_impact)
            + self.weights[2] * float(judge_confidence if judge_confidence is not None else 0.0)
            + self.weights[3] * float(evidence_strength if evidence_strength is not None else 0.0)
        )
        return min(1.0, max(0.0, rcc))

    @staticmethod
    def _calculate_judge_confidence(span: Span) -> float:
        """Use the span's bounded model confidence as the available judge signal."""
        return min(1.0, max(0.0, float(span.confidence or 0.0)))

    @staticmethod
    def _calculate_evidence_strength(span: Span, trace: Optional[Trace]) -> float:
        """Measure whether the candidate has source/output evidence to inspect."""
        if trace is None:
            return 1.0 if span.output_data else 0.0
        has_input = bool(span.input_data)
        has_output = bool(span.output_data)
        has_trace_link = any(item.span_id == span.span_id for item in trace.spans)
        return 1.0 if has_input and has_output and has_trace_link else 0.5 if has_output else 0.0
    
    def _get_downstream_impact(
        self,
        span: Span,
        propagation_analysis: PropagationAnalysis,
    ) -> float:
        """
        Get downstream impact score for a span.
        
        Args:
            span: Span to analyze
            propagation_analysis: Propagation analysis
            
        Returns:
            Impact score (0-1)
        """
        # Maximum propagation score from this span
        impact = 0.0
        for path in propagation_analysis.paths:
            if path.source_span_id == span.span_id:
                impact = max(impact, path.propagation_score)
        
        return impact
