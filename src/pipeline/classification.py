"""
Classification step: Document classification.

Uses LLM to classify document type, category, and other attributes.
"""

import logging
import json
from typing import Any, Dict, Optional

from src.models import StepInput, StepOutput
from src.pipeline.base import PipelineStep
from src.llm.ollama_client import get_ollama_client, OllamaGenerationError, OllamaJSONParseError
from src.llm.prompts import format_prompt


logger = logging.getLogger(__name__)


class ClassificationStep(PipelineStep):
    """Document classification step."""
    
    def __init__(self, llm: Optional[Any] = None, prompt_prefix: str = "", generation_options: Optional[Dict[str, Any]] = None):
        """Initialize classification step."""
        super().__init__(
            name="classification",
            description="Document classification using LLM"
        )
        self.llm = llm or get_ollama_client()
        self.prompt_prefix = prompt_prefix
        self.generation_options = generation_options or {}
    
    def execute(self, step_input: StepInput) -> StepOutput:
        """
        Classify document.
        
        Args:
            step_input: Extracted data from previous step
            
        Returns:
            Classification results
        """
        try:
            # Keep the original source available for factual grounding while
            # supplying extraction output as explicit upstream context.
            document = ""
            source_document = step_input.metadata.get("source_document", "")
            upstream_context = ""
            
            if isinstance(step_input.data, dict):
                # Check for document first
                if "document" in step_input.data:
                    document = step_input.data["document"]
                # Fall back to assertions if they exist
                elif "assertions" in step_input.data:
                    assertions = step_input.data.get("assertions", [])
                    if assertions:
                        document = ". ".join(str(a) for a in assertions)
            
            # Prefer the original document whenever Pipeline supplied it.
            if source_document:
                document = str(source_document)
                upstream_context = f"Upstream extraction output:\n{str(step_input.data)[:2000]}"

            # If still empty, use string representation
            if not document:
                document = str(step_input.data)[:1000]
            
            if not document or document.strip() == "":
                raise ValueError("No document content for classification")
            
            # Format prompt with context
            prompt = format_prompt(
                "classification",
                document=document,
                context=(upstream_context or "general document analysis") + "\nUse only source-supported facts; do not infer unstated conclusions."
            )
            if self.prompt_prefix:
                prompt = f"{self.prompt_prefix}\n\n{prompt}"
            
            # Call LLM
            try:
                options = {"temperature": 0.3, "max_attempts": 2, **self.generation_options}
                result = self.llm.generate_json(prompt, **options)
            except (OllamaGenerationError, OllamaJSONParseError) as e:
                self.logger.warning(f"LLM classification failed: {e}, using fallback")
                result = self._fallback_classification()
            
            # Extract and structure safely
            raw_conf = result.get("confidence", 0.7)
            try:
                conf = float(raw_conf)
            except (TypeError, ValueError):
                conf = 0.7
            conf = max(0.0, min(1.0, conf))

            raw_rel = result.get("relevance_score", 0.5)
            try:
                rel = float(raw_rel)
            except (TypeError, ValueError):
                rel = 0.5

            classification_result = {
                "type": result.get("type", "document"),
                "category": result.get("category", "general"),
                "subcategories": result.get("subcategories", []),
                "sentiment": result.get("sentiment", "neutral"),
                "relevance_score": rel,
                "confidence": conf,
            }
            
            output = StepOutput(
                data=classification_result,
                confidence=conf,
                metadata={"classification_method": "llm", "source_context_preserved": bool(source_document)}
            )
            
            self.logger.info(
                f"Classification: {classification_result['type']} / "
                f"{classification_result['category']}, "
                f"confidence={conf:.2f}"
            )
            return output
            
        except Exception as e:
            self.logger.error(f"Classification failed: {e}")
            raise
    
    def _fallback_classification(self) -> Dict[str, Any]:
        """
        Fallback classification using simple heuristics.
        
        Returns:
            Basic classification result
        """
        return {
            "type": "document",
            "category": "general",
            "subcategories": [],
            "sentiment": "neutral",
            "relevance_score": 0.5,
            "confidence": 0.4,
        }
