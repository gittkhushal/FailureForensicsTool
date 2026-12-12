"""
Adaptive pipeline optimizer for closed-loop self-improvement.

Provides:
- AdaptiveOptimizer: Derives tuning recommendations from root causes and builds adapted pipelines
"""

import logging
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime

from src.models.failure_models import Failure, FailureType, RootCauseAnalysis
from src.models.evaluation_models import AdaptiveRecommendation, EvaluationCase
from src.pipeline.base import Pipeline, PipelineStep
from src.pipeline.intake import IntakeStep
from src.pipeline.extraction import ExtractionStep
from src.pipeline.classification import ClassificationStep
from src.pipeline.summarization import SummarizationStep


logger = logging.getLogger(__name__)


class AdaptiveOptimizer:
    """Derives self-healing adjustments and builds adapted pipelines based on failure diagnostics."""
    
    def __init__(self):
        """Initialize optimizer."""
        self.logger = logging.getLogger(f"{__name__}")
    
    def generate_recommendations(
        self,
        failures: List[Failure],
        root_causes: Optional[List[RootCauseAnalysis]] = None,
    ) -> List[AdaptiveRecommendation]:
        """
        Analyze failures and root cause evidence to generate targeted adaptations.
        
        Args:
            failures: Detected failures
            root_causes: Optional root cause analyses
            
        Returns:
            List of AdaptiveRecommendation instances
        """
        recommendations = []
        target_steps_seen = set()
        
        for failure in failures:
            step_name = failure.step_name.lower()
            if step_name in target_steps_seen:
                continue
            
            ftype = failure.failure_type
            rec_id = str(uuid.uuid4())
            
            if ftype == FailureType.EXTRACTION_HALLUCINATION:
                rec = AdaptiveRecommendation(
                    recommendation_id=rec_id,
                    target_step=failure.step_name,
                    failure_type=ftype.value,
                    suggested_temperature=0.1,
                    prompt_guideline_prefix=(
                        "[GROUNDING CONSTRAINT]: Extract ONLY entities and assertions explicitly mentioned. "
                        "Do not infer or fabricate any unstated facts."
                    ),
                    parameter_adjustments={"temperature": 0.1, "top_p": 0.8},
                    rationale="Hallucination detected; reduced sampling temperature and enforced strict verbatim grounding constraints."
                )
                recommendations.append(rec)
                target_steps_seen.add(step_name)
                
            elif ftype == FailureType.MISCLASSIFICATION:
                rec = AdaptiveRecommendation(
                    recommendation_id=rec_id,
                    target_step=failure.step_name,
                    failure_type=ftype.value,
                    suggested_temperature=0.2,
                    prompt_guideline_prefix=(
                        "[DISAMBIGUATION GUIDELINE]: Carefully distinguish between domain, intent, and content category. "
                        "Base categorization strictly on core assertions rather than incidental keywords."
                    ),
                    parameter_adjustments={"temperature": 0.2, "top_p": 0.85},
                    rationale="Misclassification detected; added domain disambiguation guidelines and constrained categorization variance."
                )
                recommendations.append(rec)
                target_steps_seen.add(step_name)
                
            elif ftype == FailureType.INCOMPLETE_OUTPUT:
                rec = AdaptiveRecommendation(
                    recommendation_id=rec_id,
                    target_step=failure.step_name,
                    failure_type=ftype.value,
                    suggested_temperature=0.3,
                    prompt_guideline_prefix=(
                        "[COMPLETENESS MANDATE]: Provide exhaustive coverage of all extracted findings. "
                        "Do not truncate or omit secondary conclusions."
                    ),
                    parameter_adjustments={"min_length_factor": 1.25, "temperature": 0.3},
                    rationale="Incomplete output detected; enforced exhaustive key findings coverage mandate."
                )
                recommendations.append(rec)
                target_steps_seen.add(step_name)
                
            elif ftype == FailureType.TIMEOUT:
                rec = AdaptiveRecommendation(
                    recommendation_id=rec_id,
                    target_step=failure.step_name,
                    failure_type=ftype.value,
                    suggested_temperature=0.3,
                    prompt_guideline_prefix="[LATENCY CONSTRAINT]: Be concise and direct to minimize token generation overhead.",
                    parameter_adjustments={"max_tokens": 512, "model_tier": "fast"},
                    rationale="Timeout detected; constrained token generation limits and recommended fast model tier."
                )
                recommendations.append(rec)
                target_steps_seen.add(step_name)
                
            elif ftype == FailureType.PROPAGATION_ERROR:
                rec = AdaptiveRecommendation(
                    recommendation_id=rec_id,
                    target_step=failure.step_name,
                    failure_type=ftype.value,
                    suggested_temperature=0.2,
                    prompt_guideline_prefix=(
                        "[INPUT RE-VALIDATION]: Validate upstream assertions for completeness before processing. "
                        "Filter out ungrounded assertions."
                    ),
                    parameter_adjustments={"input_validation": "strict"},
                    rationale="Propagated failure detected; added upstream input sanity validation check."
                )
                recommendations.append(rec)
                target_steps_seen.add(step_name)
        
        self.logger.info(f"Generated {len(recommendations)} adaptive recommendations")
        return recommendations
    
    def generate_recommendations_from_cases(
        self,
        cases: List[EvaluationCase],
    ) -> List[AdaptiveRecommendation]:
        """Derive adaptive recommendations directly from a set of stored evaluation cases."""
        synthetic_failures = []
        for case in cases:
            ftype = FailureType.UNKNOWN
            for member in FailureType:
                if member.value == case.failure_type:
                    ftype = member
                    break
            
            synth = Failure(
                failure_id=f"synth_{case.case_id}",
                trace_id=case.trace_id,
                span_id=f"span_{case.case_id}",
                step_name=case.failing_step or case.root_cause_step or "extraction",
                failure_type=ftype,
                severity=case.severity,
            )
            synthetic_failures.append(synth)
            
        return self.generate_recommendations(synthetic_failures)
    
    def build_adapted_pipeline(
        self,
        recommendations: List[AdaptiveRecommendation],
        pipeline_name: str = "adapted_pipeline",
    ) -> Pipeline:
        """
        Build an executable pipeline with adapted guidelines applied to target steps.
        
        Args:
            recommendations: Adaptations to apply
            pipeline_name: Name for adapted pipeline
            
        Returns:
            Pipeline configured with adaptations
        """
        pipeline = Pipeline(name=pipeline_name)
        rec_map = {r.target_step.lower(): r for r in recommendations}
        
        # 1. Intake step
        pipeline.add_step(IntakeStep())
        
        def configured(step_type, factory):
            rec = rec_map.get(step_type)
            if not rec:
                return factory()
            # Prompt and decoding options belong to the step, not to mutable input.
            # This keeps source data intact and works for every pipeline position.
            options = dict(rec.parameter_adjustments)
            if "max_tokens" in options:
                options["num_predict"] = options.pop("max_tokens")
            options.pop("model_tier", None)  # model routing is selected by the caller
            options.pop("min_length_factor", None)  # prompt mandate carries this constraint
            options.pop("input_validation", None)
            return factory(prompt_prefix=rec.prompt_guideline_prefix, generation_options=options)

        pipeline.add_step(configured("extraction", ExtractionStep))
        pipeline.add_step(configured("classification", ClassificationStep))
        pipeline.add_step(configured("summarization", SummarizationStep))
        
        return pipeline
