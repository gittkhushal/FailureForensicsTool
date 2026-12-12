"""
Extraction step: Entity and information extraction.

Uses LLM to extract key entities and information from documents.
"""

import logging
import json
import re
from typing import Any, Dict, Optional

from src.models import StepInput, StepOutput
from src.pipeline.base import PipelineStep
from src.llm.ollama_client import get_ollama_client, OllamaGenerationError, OllamaJSONParseError
from src.llm.prompts import format_prompt
from src.evaluation.grounding import verify_claims, grounding_summary, _sentences


logger = logging.getLogger(__name__)


class ExtractionStep(PipelineStep):
    """Entity and information extraction step."""
    
    def __init__(self, llm: Optional[Any] = None, prompt_prefix: str = "", generation_options: Optional[Dict[str, Any]] = None):
        """Initialize extraction step."""
        super().__init__(
            name="extraction",
            description="Entity and information extraction using LLM"
        )
        self.llm = llm or get_ollama_client()
        self.prompt_prefix = prompt_prefix
        self.generation_options = generation_options or {}
    
    def execute(self, step_input: StepInput) -> StepOutput:
        """
        Extract entities and information from document.
        
        Args:
            step_input: Normalized document data
            
        Returns:
            Extracted entities and information
        """
        try:
            # Get document from input
            if isinstance(step_input.data, dict):
                document = step_input.data.get("document", "")
            else:
                document = str(step_input.data)
            
            if not document:
                raise ValueError("No document provided to extraction")
            
            # Format prompt
            prompt = f"{self.prompt_prefix}\n\n{format_prompt('extraction', document=document)}" if self.prompt_prefix else format_prompt("extraction", document=document)
            
            # Call LLM
            used_fallback = False
            try:
                options = {"temperature": 0.3, "max_attempts": 2, **self.generation_options}
                result = self.llm.generate_json(prompt, **options)
            except (OllamaGenerationError, OllamaJSONParseError) as e:
                self.logger.warning(f"LLM extraction failed: {e}, using fallback")
                result = self._fallback_extraction(document)
                used_fallback = True

            evidence_claims = verify_claims(
                list(result.get("facts", [])) + list(result.get("assertions", [])), document
            )
            grounding = grounding_summary(evidence_claims)

            # Repair only the failing extraction, with a source-bound prompt.
            # Short inputs are excluded to keep unit/single-sentence workflows fast.
            if not used_fallback and len(document) >= 100 and (
                grounding["unverified_claims"] or grounding["total_claims"] == 0
            ):
                repaired = self._grounded_retry(document)
                repaired_evidence = verify_claims(
                    list(repaired.get("facts", [])) + list(repaired.get("assertions", [])), document
                )
                repaired_grounding = grounding_summary(repaired_evidence)
                if repaired_grounding["total_claims"] and (
                    grounding["total_claims"] == 0
                    or repaired_grounding["verification_rate"] > grounding["verification_rate"]
                ):
                    result, evidence_claims, grounding = repaired, repaired_evidence, repaired_grounding

            # A JSON-shaped response with no usable facts is incomplete output,
            # not successful extraction. Use direct source sentences as a safe
            # deterministic fallback so downstream stages remain grounded.
            if not evidence_claims:
                result = self._fallback_extraction(document)
                evidence_claims = verify_claims(
                    list(result.get("facts", [])) + list(result.get("assertions", [])), document
                )
                grounding = grounding_summary(evidence_claims)
                used_fallback = True
            
            # Extract and structure safely
            raw_conf = result.get("confidence", 0.7)
            try:
                conf = float(raw_conf)
            except (TypeError, ValueError):
                conf = 0.7
            conf = max(0.0, min(1.0, conf))

            supported_claims = [item["claim"] for item in evidence_claims if item["verified"]]
            extraction_result = {
                "entities": result.get("entities", []),
                "facts": supported_claims,
                "relationships": result.get("relationships", []),
                "assertions": supported_claims,
                "evidence_claims": evidence_claims,
                "grounding": grounding,
                "confidence": conf,
            }
            
            output = StepOutput(
                data=extraction_result,
                confidence=conf,
                metadata={"extraction_method": "llm", "grounding": grounding}
            )
            
            self.logger.info(
                f"Extraction: {len(extraction_result['entities'])} entities, "
                f"confidence={conf:.2f}"
            )
            return output
            
        except Exception as e:
            self.logger.error(f"Extraction failed: {e}")
            raise

    def _grounded_retry(self, document: str) -> Dict[str, Any]:
        """Retry extraction with strict source grounding and optional tier escalation."""
        repair_prompt = (
            "[GROUNDING RETRY] Extract only claims directly supported by the document. "
            "Every fact must be close to a source sentence; omit uncertain inferences.\n\n"
            + format_prompt("extraction", document=document)
        )
        original_model = getattr(self.llm, "model", None)
        escalated = False
        try:
            # A fast local model is escalated to the standard tier for the retry.
            if original_model and "1.5b" in str(original_model) and hasattr(self.llm, "set_model"):
                self.llm.set_model("qwen2.5:7b-instruct")
                escalated = True
            return self.llm.generate_json(repair_prompt, temperature=0.1, top_p=0.8, max_attempts=2)
        except (OllamaGenerationError, OllamaJSONParseError) as error:
            self.logger.warning("Grounded extraction retry failed: %s", error)
            return self._fallback_extraction(document)
        finally:
            if escalated and original_model and hasattr(self.llm, "set_model"):
                self.llm.set_model(original_model)
    
    def _fallback_extraction(self, document: str) -> Dict[str, Any]:
        """
        Fallback extraction using simple heuristics.
        
        Args:
            document: Document text
            
        Returns:
            Basic extraction result
        """
        # Simple fallback: just return the document structure
        # Split sentence boundaries without splitting decimal values such as 842.5.
        sentences = _sentences(document)
        
        return {
            "entities": [],
            "facts": sentences[:5],  # First 5 sentences as facts
            "relationships": [],
            "assertions": sentences,
            "confidence": 0.5,
        }
