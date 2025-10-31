# """
# Generic LLM-based scoring agent for humility factors.

# This agent uses OpenAI's API to analyze interview transcripts and score
# humility factors. It serves as the base class for all LLM-based factor agents.
# """

# import json
# import time
# from typing import List, Dict, Optional, Any
# from pathlib import Path

# from backend.core.agents.base import BaseAgent
# from backend.services.llm.client import LLMClient, LLMClientError
# from backend.models.schemas import (
#     FactorName,
#     FactorScore,
#     AgentResponse,
#     AnalysisRequest,
#     EvidenceSpan
# )


# class LLMAgent(BaseAgent):
#     """
#     LLM-based agent for scoring humility factors.

#     This agent uses language models to analyze interview transcripts,
#     extracting scores, confidence levels, justifications, and evidence
#     for each humility factor.

#     The agent loads prompts from the prompts/ directory and uses
#     a structured approach:
#     1. System prompt (defines agent behavior)
#     2. Task prompt (specific analysis task with placeholders)
#     3. LLM analysis (JSON structured output)
#     4. Response parsing and validation

#     Attributes:
#         llm_client: LLM client for API calls
#         base_system_prompt: Base system prompt for all factors
#         factor_prompts: Factor-specific prompts
#     """

#     def __init__(
#         self,
#         agent_id: str,
#         factors: List[FactorName],
#         llm_client: Optional[LLMClient] = None,
#         config: Optional[Dict[str, Any]] = None
#     ):
#         """
#         Initialize the LLM agent.

#         Args:
#             agent_id: Unique identifier for this agent
#             factors: List of humility factors this agent scores
#             llm_client: LLM client instance (creates default if None)
#             config: Optional configuration dictionary
#         """
#         # Initialize prompt storage BEFORE calling parent __init__
#         # (parent will call _load_prompts which populates these)
#         self.base_system_prompt: str = ""
#         self.factor_prompts: Dict[str, Dict[str, str]] = {}

#         # Initialize base agent (this calls _load_prompts)
#         super().__init__(
#             agent_id=agent_id,
#             agent_type="llm",
#             factors=factors,
#             config=config or {}
#         )

#         # Initialize or use provided LLM client
#         if llm_client is None:
#             model = self.config.get("model", "gpt-5-mini")  # FIXED: OpenAI format, not OpenRouter
#             fallback_model = self.config.get("fallback_model", "openai/gpt-5-mini")  # OpenRouter fallback
#             temperature = self.config.get("temperature", 1.0)  # gpt-5-mini only supports 1.0
#             max_tokens = self.config.get("max_tokens", 5000)  # INCREASED for reasoning model
#             timeout = self.config.get("timeout", 45)  # Increased for longer responses

#             self.llm_client = LLMClient(
#                 model=model,
#                 fallback_model=fallback_model,
#                 temperature=temperature,
#                 max_tokens=max_tokens,
#                 timeout=timeout
#             )
#             self.logger.info(f"Created LLM client with model={model}, fallback={fallback_model}")
#         else:
#             self.llm_client = llm_client
#             self.logger.info("Using provided LLM client")

#     def _load_prompts(self) -> None:
#         """
#         Load prompt templates from files.

#         Loads:
#         1. Base system prompt (prompts/system/humility_scorer.txt)
#         2. Factor-specific prompts for each factor:
#            - system.txt (factor-specific instructions)
#            - task.txt (task template with placeholders)

#         Raises:
#             FileNotFoundError: If required prompt files are missing
#         """
#         self.logger.info("Loading prompts from files...")

#         try:
#             # Load base system prompt
#             base_prompt_path = "backend/core/prompts/system/humility_scorer.txt"
#             self.base_system_prompt = self._load_prompt_file(base_prompt_path)
#             self.logger.info(f"Loaded base system prompt ({len(self.base_system_prompt)} chars)")

#             # Load factor-specific prompts
#             for factor in self.factors:
#                 factor_name = factor.value
#                 factor_dir = f"backend/core/prompts/factors/{factor_name}"

#                 # Load system prompt for this factor
#                 system_path = f"{factor_dir}/system.txt"
#                 task_path = f"{factor_dir}/task.txt"

#                 try:
#                     system_prompt = self._load_prompt_file(system_path)
#                     task_prompt = self._load_prompt_file(task_path)

#                     self.factor_prompts[factor_name] = {
#                         "system": system_prompt,
#                         "task": task_prompt
#                     }

#                     self.logger.info(
#                         f"Loaded prompts for {factor_name}: "
#                         f"system={len(system_prompt)} chars, "
#                         f"task={len(task_prompt)} chars"
#                     )

#                 except FileNotFoundError as e:
#                     self.logger.error(f"Missing prompt file for {factor_name}: {e}")
#                     raise

#             self.logger.info(f"Successfully loaded prompts for {len(self.factor_prompts)} factors")

#         except Exception as e:
#             self.logger.error(f"Failed to load prompts: {e}")
#             raise

#     async def analyze(self, request: AnalysisRequest) -> AgentResponse:
#         """
#         Analyze a transcript and produce factor scores.

#         This method:
#         1. Validates the request
#         2. Analyzes each requested factor
#         3. Aggregates results into an AgentResponse

#         Args:
#             request: Analysis request with transcript and question

#         Returns:
#             AgentResponse with factor scores and metadata

#         Raises:
#             ValueError: If request is invalid
#             LLMClientError: If LLM analysis fails
#         """
#         start_time = time.time()
#         factor_scores: List[FactorScore] = []
#         error_msg: Optional[str] = None

#         try:
#             # Validate request
#             if not request.transcript:
#                 raise ValueError("Transcript cannot be empty")

#             # Build full transcript text
#             transcript_text = self._build_transcript_text(
#                 request.transcript,
#                 include_speaker=True
#             )

#             # Determine which factors to analyze
#             factors_to_analyze = request.factors_to_analyze or self.factors

#             # Filter to only factors this agent handles
#             factors_to_analyze = [f for f in factors_to_analyze if f in self.factors]

#             if not factors_to_analyze:
#                 self.logger.warning("No matching factors to analyze")
#                 return self._create_agent_response([], 0.0)

#             self.logger.info(
#                 f"Analyzing {len(factors_to_analyze)} factors: "
#                 f"{[f.value for f in factors_to_analyze]}"
#             )

#             # # Detect edge cases once for all factors (detect before analyzing)
#             # edge_cases = self._detect_edge_cases(transcript_text)

#             # Analyze each factor
#             for factor in factors_to_analyze:
#                 try:
#                     score = await self._analyze_factor(
#                         factor=factor,
#                         question_text=request.question.question_text,
#                         transcript_text=transcript_text,
#                         question_context=request.question.context
#                     )

#                     # # Apply edge case penalties FIRST
#                     # penalized_score_value = self._apply_edge_case_penalties(
#                     #     score=score.score,
#                     #     edge_cases=edge_cases,
#                     #     factor=factor
#                     # )
#                     # if penalized_score_value != score.score:
#                     #     score = FactorScore(
#                     #         factor_name=score.factor_name,
#                     #         score=penalized_score_value,
#                     #         confidence=score.confidence,
#                     #         justification=score.justification,
#                     #         evidence_spans=score.evidence_spans,
#                     #         agent_id=score.agent_id,
#                     #         metadata={**score.metadata, "edge_case_penalty": True, "pre_penalty_score": score.score}
#                     #     )

#                     # # Apply category calibration AFTER edge case penalties, BEFORE inversion
#                     # calibrated_score_value = self._apply_category_calibration(
#                     #     score=score.score,
#                     #     transcript=transcript_text,
#                     #     factor=factor
#                     # )
#                     # if calibrated_score_value != score.score:
#                     #     # Update score with calibrated value
#                     #     score = FactorScore(
#                     #         factor_name=score.factor_name,
#                     #         score=calibrated_score_value,
#                     #         confidence=score.confidence,
#                     #         justification=score.justification,
#                     #         evidence_spans=score.evidence_spans,
#                     #         agent_id=score.agent_id,
#                     #         metadata={**score.metadata, "calibrated": True, "pre_calibration_score": score.score}
#                     #     )

#                     # # CRITICAL: Apply inverted factor logic if needed (AFTER all adjustments)
#                     # score = self._apply_inverted_factor_logic(factor, score)

#                     factor_scores.append(score)
#                     self.logger.info(
#                         f"Scored {factor.value}: {score.score:.2f} "
#                         f"(confidence: {score.confidence:.2f})"
#                     )

#                 except Exception as e:
#                     self.logger.error(f"Failed to analyze {factor.value}: {e}", exc_info=True)
#                     # Continue with other factors
#                     continue

#             # Validate all scores
#             factor_scores = self._validate_response(factor_scores, transcript_text)

#         except Exception as e:
#             error_msg = f"Analysis failed: {str(e)}"
#             self.logger.error(error_msg, exc_info=True)

#         finally:
#             execution_time_ms = (time.time() - start_time) * 1000

#         return self._create_agent_response(
#             factor_scores=factor_scores,
#             execution_time_ms=execution_time_ms,
#             error=error_msg
#         )

#     async def _analyze_factor(
#         self,
#         factor: FactorName,
#         question_text: str,
#         transcript_text: str,
#         question_context: Optional[str] = None
#     ) -> FactorScore:
#         """
#         Analyze a single humility factor using LLM.

#         Args:
#             factor: The factor to analyze
#             question_text: The interview question
#             transcript_text: Full transcript as string
#             question_context: Optional question context

#         Returns:
#             FactorScore with LLM's analysis

#         Raises:
#             LLMClientError: If LLM call fails
#             ValueError: If response parsing fails
#         """
#         # Build prompts
#         system_prompt = self._get_factor_system_prompt(factor)
#         user_prompt = self._build_task_prompt(
#             factor=factor,
#             question_text=question_text,
#             transcript_text=transcript_text,
#             question_context=question_context
#         )

#         # COMPREHENSIVE LOGGING - Log everything for debugging
#         self.logger.info("=" * 80)
#         self.logger.info(f"ANALYZING FACTOR: {factor.value}")
#         self.logger.info(f"Transcript length: {len(transcript_text)} chars")
#         self.logger.info(f"Transcript first 200 chars: {transcript_text[:200]}...")
#         self.logger.info(f"Question: {question_text}")
#         self.logger.info(f"System prompt length: {len(system_prompt)} chars")
#         self.logger.info(f"User prompt length: {len(user_prompt)} chars")
#         self.logger.debug(f"Full user prompt:\n{user_prompt[:500]}...")

#         # Call LLM with JSON response format
#         # Use higher max_tokens (5000) for reasoning model to prevent truncation
#         try:
#             response_json = await self.llm_client.complete_json(
#                 system_prompt=system_prompt,
#                 user_prompt=user_prompt,
#                 max_tokens=5000  # INCREASED for reasoning model overhead
#             )

#             # Log raw LLM response
#             self.logger.info(f"LLM raw response: {response_json}")

#             # Parse response into FactorScore
#             factor_score = self._parse_llm_response(
#                 response_json=response_json,
#                 factor=factor,
#                 transcript_text=transcript_text
#             )

#             # Log parsed results
#             self.logger.info(f"LLM parsed score: {factor_score.score}")
#             self.logger.info(f"LLM confidence: {factor_score.confidence}")
#             self.logger.info(f"LLM justification: {factor_score.justification}")
#             self.logger.info(f"LLM evidence count: {len(factor_score.evidence_spans)}")
#             if factor_score.evidence_spans:
#                 self.logger.info(f"LLM evidence samples: {[e.text for e in factor_score.evidence_spans[:3]]}")
#             self.logger.info("=" * 80)

#             return factor_score

#         except LLMClientError as e:
#             self.logger.error(f"LLM call failed for {factor.value}: {e}")
#             raise

#         except Exception as e:
#             self.logger.error(f"Failed to analyze {factor.value}: {e}")
#             raise

#     def _get_factor_system_prompt(self, factor: FactorName) -> str:
#         """
#         Build complete system prompt for a factor.

#         Combines:
#         1. Base system prompt (general humility scoring instructions)
#         2. Factor-specific system prompt (factor definition and guidelines)

#         Args:
#             factor: The factor to build prompt for

#         Returns:
#             Complete system prompt string

#         Raises:
#             KeyError: If factor prompts not loaded
#         """
#         factor_name = factor.value

#         if factor_name not in self.factor_prompts:
#             raise KeyError(f"Prompts not loaded for factor: {factor_name}")

#         # Combine base + factor-specific
#         factor_system = self.factor_prompts[factor_name]["system"]

#         combined_prompt = f"""{self.base_system_prompt}

# ---

# FACTOR-SPECIFIC INSTRUCTIONS:
# {factor_system}
# """

#         return combined_prompt

#     def _build_task_prompt(
#         self,
#         factor: FactorName,
#         question_text: str,
#         transcript_text: str,
#         question_context: Optional[str] = None
#     ) -> str:
#         """
#         Build task prompt with placeholder substitution.

#         Takes the factor's task template and fills in:
#         - {question} -> interview question
#         - {transcript} -> full transcript
#         - {context} -> question context (if provided)
#         - {factor_name} -> factor name

#         Args:
#             factor: The factor being analyzed
#             question_text: Interview question
#             transcript_text: Full transcript
#             question_context: Optional context

#         Returns:
#             Task prompt with all placeholders filled

#         Raises:
#             KeyError: If factor task template not loaded
#         """
#         factor_name = factor.value

#         if factor_name not in self.factor_prompts:
#             raise KeyError(f"Task template not loaded for factor: {factor_name}")

#         # Get task template
#         task_template = self.factor_prompts[factor_name]["task"]

#         # Build context section
#         context_section = ""
#         if question_context:
#             context_section = f"\n\nQUESTION CONTEXT:\n{question_context}"

#         # Fill placeholders - match template variable names exactly
#         filled_prompt = task_template.replace("{question}", question_text)
#         filled_prompt = filled_prompt.replace("{transcript}", transcript_text)
#         filled_prompt = filled_prompt.replace("{context}", context_section)
#         filled_prompt = filled_prompt.replace("{factor_name}", factor_name)

#         # Also support alternative placeholder names for compatibility
#         filled_prompt = filled_prompt.replace("{question_text}", question_text)
#         filled_prompt = filled_prompt.replace("{transcript_text}", transcript_text)

#         return filled_prompt

#     def _parse_llm_response(
#         self,
#         response_json: Dict[str, Any],
#         factor: FactorName,
#         transcript_text: str
#     ) -> FactorScore:
#         """
#         Parse LLM JSON response into FactorScore.

#         Expected JSON format:
#         {
#             "score": 8.5,
#             "confidence": 0.9,
#             "justification": "Clear acknowledgment of mistakes...",
#             "evidence": [
#                 "I made a mistake in the design",
#                 "It was my fault"
#             ]
#         }

#         Args:
#             response_json: Parsed JSON from LLM
#             factor: The factor that was analyzed
#             transcript_text: Full transcript for evidence extraction

#         Returns:
#             FactorScore object

#         Raises:
#             ValueError: If response format is invalid
#         """
#         try:
#             # Extract required fields
#             score = float(response_json.get("score", 0.0))
#             confidence = float(response_json.get("confidence", 0.0))
#             justification = str(response_json.get("justification", ""))
#             evidence_texts = response_json.get("evidence", [])

#             # Validate basic fields
#             if not (0.0 <= score <= 10.0):
#                 self.logger.warning(f"Score {score} out of range, clamping")
#                 score = max(0.0, min(10.0, score))

#             if not (0.0 <= confidence <= 1.0):
#                 self.logger.warning(f"Confidence {confidence} out of range, clamping")
#                 confidence = max(0.0, min(1.0, confidence))

#             if not justification or len(justification) < 10:
#                 raise ValueError("Justification must be at least 10 characters")

#             if len(justification) > 200:
#                 self.logger.warning("Justification too long, truncating")
#                 justification = justification[:197] + "..."

#             # Extract evidence spans
#             evidence_spans: List[EvidenceSpan] = []
#             if evidence_texts and isinstance(evidence_texts, list):
#                 evidence_spans = self._extract_evidence_spans(
#                     transcript_text=transcript_text,
#                     evidence_texts=evidence_texts,
#                     max_spans=10,
#                     fuzzy_match=True
#                 )

#             # Create FactorScore
#             factor_score = FactorScore(
#                 factor_name=factor,
#                 score=score,
#                 confidence=confidence,
#                 justification=justification,
#                 evidence_spans=evidence_spans,
#                 agent_id=self.agent_id,
#                 metadata={
#                     "model": self.llm_client.model,
#                     "temperature": self.llm_client.temperature,
#                     "evidence_count": len(evidence_spans)
#                 }
#             )

#             # Validate score-evidence consistency
#             is_valid = self._validate_score_evidence_consistency(
#                 score=score,
#                 evidence_texts=evidence_texts,
#                 factor=factor
#             )

#             if not is_valid:
#                 self.logger.warning(
#                     f"Score-evidence mismatch detected for {factor.value}: "
#                     f"score={score:.2f} but evidence doesn't support it"
#                 )
#                 # Optionally adjust confidence down when mismatch detected
#                 factor_score.confidence = max(0.3, factor_score.confidence - 0.2)

#             return factor_score

#         except KeyError as e:
#             raise ValueError(f"Missing required field in LLM response: {e}")

#         except (TypeError, ValueError) as e:
#             raise ValueError(f"Invalid LLM response format: {e}")

#     def _validate_score_evidence_consistency(
#         self,
#         score: float,
#         evidence_texts: List[str],
#         factor: FactorName
#     ) -> bool:
#         """
#         Validate that score matches evidence sentiment.

#         Checks if the provided evidence supports the given score. For example,
#         high scores should have positive evidence, inverted factors should have
#         appropriate negative/positive indicators.

#         Args:
#             score: The score assigned (0-10)
#             evidence_texts: List of evidence quotes
#             factor: The factor being scored

#         Returns:
#             True if score matches evidence, False if mismatch detected
#         """
#         if not evidence_texts:
#             # No evidence - can't validate, assume valid but log
#             self.logger.debug(f"No evidence provided for {factor.value}, cannot validate")
#             return True

#         # Combine all evidence into one text for analysis
#         evidence_combined = " ".join(evidence_texts).lower()

#         # Define inverted factors (HIGH score = negative trait)
#         inverted_factors = [
#             FactorName.BLAME_SHIFT,
#             FactorName.BRAG_FLAG,
#             FactorName.KNOW_IT_ALL
#         ]

#         is_inverted = factor in inverted_factors

#         # Define positive and negative keywords
#         if is_inverted:
#             # For inverted factors:
#             # HIGH score (7-10) should have NEGATIVE keywords (arrogance indicators)
#             # LOW score (1-4) should have POSITIVE keywords (humility indicators)

#             negative_keywords = [
#                 # Blame shift indicators
#                 "fault", "blame", "their", "they didn't", "not my", "wasn't told",
#                 "impossible", "unfair", "beyond my control",
#                 # Bragging indicators
#                 "best", "greatest", "top", "perfect", "exceptional", "amazing",
#                 "outperformed", "superior", "only one", "single-handedly",
#                 # Know-it-all indicators
#                 "obviously", "clearly", "of course", "never wrong", "already knew",
#                 "simple", "basic", "trivial", "everyone knows"
#             ]

#             positive_keywords = [
#                 # Humility/accountability indicators
#                 "my mistake", "my fault", "I was wrong", "I should have", "my responsibility",
#                 "team", "we", "together", "helped by", "thanks to",
#                 "learned", "don't know", "not sure", "need to learn"
#             ]

#             # Count keyword matches
#             negative_count = sum(1 for kw in negative_keywords if kw in evidence_combined)
#             positive_count = sum(1 for kw in positive_keywords if kw in evidence_combined)

#             # For high scores (7-10), expect more negative keywords
#             if score >= 7.0:
#                 if positive_count > negative_count:
#                     self.logger.warning(
#                         f"Inverted factor {factor.value}: High score {score:.2f} but "
#                         f"evidence has more positive ({positive_count}) than negative ({negative_count}) keywords"
#                     )
#                     return False

#             # For low scores (1-4), expect more positive keywords
#             elif score <= 4.0:
#                 if negative_count > positive_count:
#                     self.logger.warning(
#                         f"Inverted factor {factor.value}: Low score {score:.2f} but "
#                         f"evidence has more negative ({negative_count}) than positive ({positive_count}) keywords"
#                     )
#                     return False

#         else:
#             # For normal factors:
#             # HIGH score (7-10) should have POSITIVE keywords (humility indicators)
#             # LOW score (1-4) should have NEGATIVE keywords (arrogance indicators)

#             positive_keywords = [
#                 "my mistake", "my fault", "I was wrong", "I should have",
#                 "learned", "grew from", "taught me", "realized",
#                 "team", "we", "together", "thanks to", "helped by",
#                 "grateful", "appreciated", "fortunate",
#                 "don't know", "not sure", "need to learn", "open to",
#                 "changed my mind", "they were right", "good point"
#             ]

#             negative_keywords = [
#                 "not my fault", "their fault", "they didn't", "blame",
#                 "perfect", "best", "always right", "never wrong",
#                 "obviously", "of course", "clearly", "everyone knows",
#                 "single-handedly", "only I", "all me"
#             ]

#             positive_count = sum(1 for kw in positive_keywords if kw in evidence_combined)
#             negative_count = sum(1 for kw in negative_keywords if kw in evidence_combined)

#             # For high scores (7-10), expect more positive keywords
#             if score >= 7.0:
#                 if negative_count > positive_count:
#                     self.logger.warning(
#                         f"Normal factor {factor.value}: High score {score:.2f} but "
#                         f"evidence has more negative ({negative_count}) than positive ({positive_count}) keywords"
#                     )
#                     return False

#             # For low scores (1-4), expect more negative keywords
#             elif score <= 4.0:
#                 if positive_count > negative_count:
#                     self.logger.warning(
#                         f"Normal factor {factor.value}: Low score {score:.2f} but "
#                         f"evidence has more positive ({positive_count}) than negative ({negative_count}) keywords"
#                     )
#                     return False

#         # Passed validation
#         return True

#     def _parse_llm_response_fallback(
#         self,
#         response_text: str,
#         factor: FactorName
#     ) -> FactorScore:
#         """
#         Fallback parser for non-JSON responses.

#         Attempts to extract score information from free-form text
#         when JSON parsing fails.

#         Args:
#             response_text: Raw LLM response text
#             factor: The factor being analyzed

#         Returns:
#             FactorScore with best-effort parsing
#         """
#         self.logger.warning(f"Using fallback parser for {factor.value}")

#         # Try to extract score
#         import re
#         score_match = re.search(r'score[:\s]+(\d+(?:\.\d+)?)', response_text, re.IGNORECASE)
#         score = float(score_match.group(1)) if score_match else 5.0

#         # Try to extract confidence
#         conf_match = re.search(r'confidence[:\s]+(\d+(?:\.\d+)?)', response_text, re.IGNORECASE)
#         confidence = float(conf_match.group(1)) if conf_match else 0.5

#         # Normalize if needed
#         if confidence > 1.0:
#             confidence = confidence / 100.0

#         # Use first 200 chars as justification
#         justification = response_text[:200].strip()
#         if not justification:
#             justification = f"Unable to parse detailed justification for {factor.value}"

#         return FactorScore(
#             factor_name=factor,
#             score=max(0.0, min(10.0, score)),
#             confidence=max(0.0, min(1.0, confidence)),
#             justification=justification,
#             evidence_spans=[],
#             agent_id=self.agent_id,
#             metadata={"fallback_parsing": True}
#         )

#     async def analyze_single_factor(
#         self,
#         factor: FactorName,
#         question_text: str,
#         transcript_text: str
#     ) -> FactorScore:
#         """
#         Convenience method to analyze a single factor.

#         Args:
#             factor: Factor to analyze
#             question_text: Interview question
#             transcript_text: Transcript as string

#         Returns:
#             FactorScore for the requested factor
#         """
#         if factor not in self.factors:
#             raise ValueError(f"Agent not configured for factor: {factor.value}")

#         return await self._analyze_factor(
#             factor=factor,
#             question_text=question_text,
#             transcript_text=transcript_text
#         )

#     def get_supported_factors(self) -> List[str]:
#         """
#         Get list of factors this agent supports.

#         Returns:
#             List of factor names as strings
#         """
#         return [f.value for f in self.factors]

#     def __repr__(self) -> str:
#         """String representation of agent."""
#         return (
#             f"LLMAgent("
#             f"id={self.agent_id}, "
#             f"factors={[f.value for f in self.factors]}, "
#             f"model={self.llm_client.model}"
#             f")"
#         )








"""
Generic LLM-based scoring agent for humility factors.

This agent uses OpenAI's API to analyze interview transcripts and score
humility factors. It serves as the base class for all LLM-based factor agents.
"""

import json
import time
from typing import List, Dict, Optional, Any
from pathlib import Path

from backend.core.agents.base import BaseAgent
from backend.services.llm.client import LLMClient, LLMClientError
from backend.models.schemas import (
    FactorName,
    FactorScore,
    AgentResponse,
    AnalysisRequest,
    EvidenceSpan
)


class LLMAgent(BaseAgent):
    """
    LLM-based agent for scoring humility factors.

    This agent uses language models to analyze interview transcripts,
    extracting scores, confidence levels, justifications, and evidence
    for each humility factor.

    The agent loads prompts from the prompts/ directory and uses
    a structured approach:
    1. System prompt (defines agent behavior)
    2. Task prompt (specific analysis task with placeholders)
    3. LLM analysis (JSON structured output)
    4. Response parsing and validation

    Attributes:
        llm_client: LLM client for API calls
        base_system_prompt: Base system prompt for all factors
        factor_prompts: Factor-specific prompts
    """

    def __init__(
        self,
        agent_id: str,
        factors: List[FactorName],
        llm_client: Optional[LLMClient] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the LLM agent.

        Args:
            agent_id: Unique identifier for this agent
            factors: List of humility factors this agent scores
            llm_client: LLM client instance (creates default if None)
            config: Optional configuration dictionary
        """
        # Initialize prompt storage BEFORE calling parent __init__
        # (parent will call _load_prompts which populates these)
        self.base_system_prompt: str = ""
        self.factor_prompts: Dict[str, Dict[str, str]] = {}

        # Initialize base agent (this calls _load_prompts)
        super().__init__(
            agent_id=agent_id,
            agent_type="llm",
            factors=factors,
            config=config or {}
        )

        # Initialize or use provided LLM client
        if llm_client is None:
            model = self.config.get("model", "gpt-5-mini")  # FIXED: OpenAI format, not OpenRouter
            fallback_model = self.config.get("fallback_model", "openai/gpt-5-mini")  # OpenRouter fallback
            temperature = self.config.get("temperature", 1.0)  # gpt-5-mini only supports 1.0
            max_tokens = self.config.get("max_tokens", 5000)  # INCREASED for reasoning model
            timeout = self.config.get("timeout", 45)  # Increased for longer responses

            self.llm_client = LLMClient(
                model=model,
                fallback_model=fallback_model,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout
            )
            self.logger.info(f"Created LLM client with model={model}, fallback={fallback_model}")
        else:
            self.llm_client = llm_client
            self.logger.info("Using provided LLM client")

    def _load_prompts(self) -> None:
        """
        Load prompt templates from files.

        Loads:
        1. Base system prompt (prompts/system/humility_scorer.txt)
        2. Factor-specific prompts for each factor:
           - system.txt (factor-specific instructions)
           - task.txt (task template with placeholders)

        Raises:
            FileNotFoundError: If required prompt files are missing
        """
        self.logger.info("Loading prompts from files...")

        try:
            # Load base system prompt
            base_prompt_path = "backend/core/prompts/system/humility_scorer.txt"
            self.base_system_prompt = self._load_prompt_file(base_prompt_path)
            self.logger.info(f"Loaded base system prompt ({len(self.base_system_prompt)} chars)")

            # Load factor-specific prompts
            for factor in self.factors:
                factor_name = factor.value
                factor_dir = f"backend/core/prompts/factors/{factor_name}"

                # Load system prompt for this factor
                system_path = f"{factor_dir}/system.txt"
                task_path = f"{factor_dir}/task.txt"

                try:
                    system_prompt = self._load_prompt_file(system_path)
                    task_prompt = self._load_prompt_file(task_path)

                    self.factor_prompts[factor_name] = {
                        "system": system_prompt,
                        "task": task_prompt
                    }

                    self.logger.info(
                        f"Loaded prompts for {factor_name}: "
                        f"system={len(system_prompt)} chars, "
                        f"task={len(task_prompt)} chars"
                    )

                except FileNotFoundError as e:
                    self.logger.error(f"Missing prompt file for {factor_name}: {e}")
                    raise

            self.logger.info(f"Successfully loaded prompts for {len(self.factor_prompts)} factors")

        except Exception as e:
            self.logger.error(f"Failed to load prompts: {e}")
            raise

    async def analyze(self, request: AnalysisRequest) -> AgentResponse:
        """
        Analyze a transcript and produce factor scores.

        This method:
        1. Validates the request
        2. Analyzes each requested factor
        3. Aggregates results into an AgentResponse

        Args:
            request: Analysis request with transcript and question

        Returns:
            AgentResponse with factor scores and metadata

        Raises:
            ValueError: If request is invalid
            LLMClientError: If LLM analysis fails
        """
        start_time = time.time()
        factor_scores: List[FactorScore] = []
        error_msg: Optional[str] = None

        try:
            # Validate request
            if not request.transcript:
                raise ValueError("Transcript cannot be empty")

            # Build full transcript text
            transcript_text = self._build_transcript_text(
                request.transcript,
                include_speaker=True
            )

            # Determine which factors to analyze
            factors_to_analyze = request.factors_to_analyze or self.factors

            # Filter to only factors this agent handles
            factors_to_analyze = [f for f in factors_to_analyze if f in self.factors]

            if not factors_to_analyze:
                self.logger.warning("No matching factors to analyze")
                return self._create_agent_response([], 0.0)

            self.logger.info(
                f"Analyzing {len(factors_to_analyze)} factors: "
                f"{[f.value for f in factors_to_analyze]}"
            )

            # Analyze each factor
            for factor in factors_to_analyze:
                try:
                    score = await self._analyze_factor(
                        factor=factor,
                        question_text=request.question.question_text,
                        transcript_text=transcript_text,
                        question_context=request.question.context
                    )
                    factor_scores.append(score)
                    self.logger.info(
                        f"Scored {factor.value}: {score.score:.2f} "
                        f"(confidence: {score.confidence:.2f})"
                    )

                except Exception as e:
                    self.logger.error(f"Failed to analyze {factor.value}: {e}", exc_info=True)
                    # Continue with other factors
                    continue

            # Validate all scores
            factor_scores = self._validate_response(factor_scores, transcript_text)

        except Exception as e:
            error_msg = f"Analysis failed: {str(e)}"
            self.logger.error(error_msg, exc_info=True)

        finally:
            execution_time_ms = (time.time() - start_time) * 1000

        return self._create_agent_response(
            factor_scores=factor_scores,
            execution_time_ms=execution_time_ms,
            error=error_msg
        )

    async def _analyze_factor(
        self,
        factor: FactorName,
        question_text: str,
        transcript_text: str,
        question_context: Optional[str] = None
    ) -> FactorScore:
        """
        Analyze a single humility factor using LLM.

        Args:
            factor: The factor to analyze
            question_text: The interview question
            transcript_text: Full transcript as string
            question_context: Optional question context

        Returns:
            FactorScore with LLM's analysis

        Raises:
            LLMClientError: If LLM call fails
            ValueError: If response parsing fails
        """
        # Build prompts
        system_prompt = self._get_factor_system_prompt(factor)
        user_prompt = self._build_task_prompt(
            factor=factor,
            question_text=question_text,
            transcript_text=transcript_text,
            question_context=question_context
        )

        # COMPREHENSIVE LOGGING - Log everything for debugging
        self.logger.info("=" * 80)
        self.logger.info(f"ANALYZING FACTOR: {factor.value}")
        self.logger.info(f"Transcript length: {len(transcript_text)} chars")
        self.logger.info(f"Transcript first 200 chars: {transcript_text[:200]}...")
        self.logger.info(f"Question: {question_text}")
        self.logger.info(f"System prompt length: {len(system_prompt)} chars")
        self.logger.info(f"User prompt length: {len(user_prompt)} chars")
        self.logger.debug(f"Full user prompt:\n{user_prompt[:500]}...")

        # Call LLM with JSON response format
        # Use higher max_tokens (5000) for reasoning model to prevent truncation
        try:
            response_json = await self.llm_client.complete_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=5000  # INCREASED for reasoning model overhead
            )

            # Log raw LLM response
            self.logger.info(f"LLM raw response: {response_json}")

            # Parse response into FactorScore
            factor_score = self._parse_llm_response(
                response_json=response_json,
                factor=factor,
                transcript_text=transcript_text
            )

            # Log parsed results
            self.logger.info(f"LLM parsed score: {factor_score.score}")
            self.logger.info(f"LLM confidence: {factor_score.confidence}")
            self.logger.info(f"LLM justification: {factor_score.justification}")
            self.logger.info(f"LLM evidence count: {len(factor_score.evidence_spans)}")
            if factor_score.evidence_spans:
                self.logger.info(f"LLM evidence samples: {[e.text for e in factor_score.evidence_spans[:3]]}")
            self.logger.info("=" * 80)

            return factor_score

        except LLMClientError as e:
            self.logger.error(f"LLM call failed for {factor.value}: {e}")
            raise

        except Exception as e:
            self.logger.error(f"Failed to analyze {factor.value}: {e}")
            raise

    def _get_factor_system_prompt(self, factor: FactorName) -> str:
        """
        Build complete system prompt for a factor.

        Combines:
        1. Base system prompt (general humility scoring instructions)
        2. Factor-specific system prompt (factor definition and guidelines)

        Args:
            factor: The factor to build prompt for

        Returns:
            Complete system prompt string

        Raises:
            KeyError: If factor prompts not loaded
        """
        factor_name = factor.value

        if factor_name not in self.factor_prompts:
            raise KeyError(f"Prompts not loaded for factor: {factor_name}")

        # Combine base + factor-specific
        factor_system = self.factor_prompts[factor_name]["system"]

        combined_prompt = f"""{self.base_system_prompt}

---

FACTOR-SPECIFIC INSTRUCTIONS:
{factor_system}
"""

        return combined_prompt

    def _build_task_prompt(
        self,
        factor: FactorName,
        question_text: str,
        transcript_text: str,
        question_context: Optional[str] = None
    ) -> str:
        """
        Build task prompt with placeholder substitution.

        Takes the factor's task template and fills in:
        - {question} -> interview question
        - {transcript} -> full transcript
        - {context} -> question context (if provided)
        - {factor_name} -> factor name

        Args:
            factor: The factor being analyzed
            question_text: Interview question
            transcript_text: Full transcript
            question_context: Optional context

        Returns:
            Task prompt with all placeholders filled

        Raises:
            KeyError: If factor task template not loaded
        """
        factor_name = factor.value

        if factor_name not in self.factor_prompts:
            raise KeyError(f"Task template not loaded for factor: {factor_name}")

        # Get task template
        task_template = self.factor_prompts[factor_name]["task"]

        # Build context section
        context_section = ""
        if question_context:
            context_section = f"\n\nQUESTION CONTEXT:\n{question_context}"

        # Fill placeholders - match template variable names exactly
        filled_prompt = task_template.replace("{question}", question_text)
        filled_prompt = filled_prompt.replace("{transcript}", transcript_text)
        filled_prompt = filled_prompt.replace("{context}", context_section)
        filled_prompt = filled_prompt.replace("{factor_name}", factor_name)

        # Also support alternative placeholder names for compatibility
        filled_prompt = filled_prompt.replace("{question_text}", question_text)
        filled_prompt = filled_prompt.replace("{transcript_text}", transcript_text)

        return filled_prompt

    def _parse_llm_response(
        self,
        response_json: Dict[str, Any],
        factor: FactorName,
        transcript_text: str
    ) -> FactorScore:
        """
        Parse LLM JSON response into FactorScore.

        Expected JSON format:
        {
            "score": 8.5,
            "confidence": 0.9,
            "justification": "Clear acknowledgment of mistakes...",
            "evidence": [
                "I made a mistake in the design",
                "It was my fault"
            ]
        }

        Args:
            response_json: Parsed JSON from LLM
            factor: The factor that was analyzed
            transcript_text: Full transcript for evidence extraction

        Returns:
            FactorScore object

        Raises:
            ValueError: If response format is invalid
        """
        try:
            # Extract required fields
            score = float(response_json.get("score", 0.0))
            confidence = float(response_json.get("confidence", 0.0))
            justification = str(response_json.get("justification", ""))
            evidence_texts = response_json.get("evidence", [])

            # Validate basic fields
            if not (0.0 <= score <= 10.0):
                self.logger.warning(f"Score {score} out of range, clamping")
                score = max(0.0, min(10.0, score))

            if not (0.0 <= confidence <= 1.0):
                self.logger.warning(f"Confidence {confidence} out of range, clamping")
                confidence = max(0.0, min(1.0, confidence))

            if not justification or len(justification) < 10:
                raise ValueError("Justification must be at least 10 characters")

            if len(justification) > 200:
                self.logger.warning("Justification too long, truncating")
                justification = justification[:197] + "..."

            # Extract evidence spans
            evidence_spans: List[EvidenceSpan] = []
            if evidence_texts and isinstance(evidence_texts, list):
                evidence_spans = self._extract_evidence_spans(
                    transcript_text=transcript_text,
                    evidence_texts=evidence_texts,
                    max_spans=10,
                    fuzzy_match=True
                )

            # Create FactorScore
            factor_score = FactorScore(
                factor_name=factor,
                score=score,
                confidence=confidence,
                justification=justification,
                evidence_spans=evidence_spans,
                agent_id=self.agent_id,
                metadata={
                    "model": self.llm_client.model,
                    "temperature": self.llm_client.temperature,
                    "evidence_count": len(evidence_spans)
                }
            )

            # Validate score-evidence consistency
            is_valid = self._validate_score_evidence_consistency(
                score=score,
                evidence_texts=evidence_texts,
                factor=factor
            )

            if not is_valid:
                self.logger.warning(
                    f"Score-evidence mismatch detected for {factor.value}: "
                    f"score={score:.2f} but evidence doesn't support it"
                )
                # Optionally adjust confidence down when mismatch detected
                factor_score.confidence = max(0.3, factor_score.confidence - 0.2)

            return factor_score

        except KeyError as e:
            raise ValueError(f"Missing required field in LLM response: {e}")

        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid LLM response format: {e}")

    def _validate_score_evidence_consistency(
        self,
        score: float,
        evidence_texts: List[str],
        factor: FactorName
    ) -> bool:
        """
        Validate that score matches evidence sentiment.

        Checks if the provided evidence supports the given score. For example,
        high scores should have positive evidence, inverted factors should have
        appropriate negative/positive indicators.

        Args:
            score: The score assigned (0-10)
            evidence_texts: List of evidence quotes
            factor: The factor being scored

        Returns:
            True if score matches evidence, False if mismatch detected
        """
        if not evidence_texts:
            # No evidence - can't validate, assume valid but log
            self.logger.debug(f"No evidence provided for {factor.value}, cannot validate")
            return True

        # Combine all evidence into one text for analysis
        evidence_combined = " ".join(evidence_texts).lower()

        # Define inverted factors (HIGH score = negative trait)
        inverted_factors = [
            FactorName.BLAME_SHIFT,
            FactorName.BRAG_FLAG,
            FactorName.KNOW_IT_ALL
        ]

        is_inverted = factor in inverted_factors

        # Define positive and negative keywords
        if is_inverted:
            # For inverted factors:
            # HIGH score (7-10) should have NEGATIVE keywords (arrogance indicators)
            # LOW score (1-4) should have POSITIVE keywords (humility indicators)

            negative_keywords = [
                # Blame shift indicators
                "fault", "blame", "their", "they didn't", "not my", "wasn't told",
                "impossible", "unfair", "beyond my control",
                # Bragging indicators
                "best", "greatest", "top", "perfect", "exceptional", "amazing",
                "outperformed", "superior", "only one", "single-handedly",
                # Know-it-all indicators
                "obviously", "clearly", "of course", "never wrong", "already knew",
                "simple", "basic", "trivial", "everyone knows"
            ]

            positive_keywords = [
                # Humility/accountability indicators
                "my mistake", "my fault", "I was wrong", "I should have", "my responsibility",
                "team", "we", "together", "helped by", "thanks to",
                "learned", "don't know", "not sure", "need to learn"
            ]

            # Count keyword matches
            negative_count = sum(1 for kw in negative_keywords if kw in evidence_combined)
            positive_count = sum(1 for kw in positive_keywords if kw in evidence_combined)

            # For high scores (7-10), expect more negative keywords
            if score >= 7.0:
                if positive_count > negative_count:
                    self.logger.warning(
                        f"Inverted factor {factor.value}: High score {score:.2f} but "
                        f"evidence has more positive ({positive_count}) than negative ({negative_count}) keywords"
                    )
                    return False

            # For low scores (1-4), expect more positive keywords
            elif score <= 4.0:
                if negative_count > positive_count:
                    self.logger.warning(
                        f"Inverted factor {factor.value}: Low score {score:.2f} but "
                        f"evidence has more negative ({negative_count}) than positive ({positive_count}) keywords"
                    )
                    return False

        else:
            # For normal factors:
            # HIGH score (7-10) should have POSITIVE keywords (humility indicators)
            # LOW score (1-4) should have NEGATIVE keywords (arrogance indicators)

            positive_keywords = [
                "my mistake", "my fault", "I was wrong", "I should have",
                "learned", "grew from", "taught me", "realized",
                "team", "we", "together", "thanks to", "helped by",
                "grateful", "appreciated", "fortunate",
                "don't know", "not sure", "need to learn", "open to",
                "changed my mind", "they were right", "good point"
            ]

            negative_keywords = [
                "not my fault", "their fault", "they didn't", "blame",
                "perfect", "best", "always right", "never wrong",
                "obviously", "of course", "clearly", "everyone knows",
                "single-handedly", "only I", "all me"
            ]

            positive_count = sum(1 for kw in positive_keywords if kw in evidence_combined)
            negative_count = sum(1 for kw in negative_keywords if kw in evidence_combined)

            # For high scores (7-10), expect more positive keywords
            if score >= 7.0:
                if negative_count > positive_count:
                    self.logger.warning(
                        f"Normal factor {factor.value}: High score {score:.2f} but "
                        f"evidence has more negative ({negative_count}) than positive ({positive_count}) keywords"
                    )
                    return False

            # For low scores (1-4), expect more negative keywords
            elif score <= 4.0:
                if positive_count > negative_count:
                    self.logger.warning(
                        f"Normal factor {factor.value}: Low score {score:.2f} but "
                        f"evidence has more positive ({positive_count}) than negative ({negative_count}) keywords"
                    )
                    return False

        # Passed validation
        return True

    def _parse_llm_response_fallback(
        self,
        response_text: str,
        factor: FactorName
    ) -> FactorScore:
        """
        Fallback parser for non-JSON responses.

        Attempts to extract score information from free-form text
        when JSON parsing fails.

        Args:
            response_text: Raw LLM response text
            factor: The factor being analyzed

        Returns:
            FactorScore with best-effort parsing
        """
        self.logger.warning(f"Using fallback parser for {factor.value}")

        # Try to extract score
        import re
        score_match = re.search(r'score[:\s]+(\d+(?:\.\d+)?)', response_text, re.IGNORECASE)
        score = float(score_match.group(1)) if score_match else 5.0

        # Try to extract confidence
        conf_match = re.search(r'confidence[:\s]+(\d+(?:\.\d+)?)', response_text, re.IGNORECASE)
        confidence = float(conf_match.group(1)) if conf_match else 0.5

        # Normalize if needed
        if confidence > 1.0:
            confidence = confidence / 100.0

        # Use first 200 chars as justification
        justification = response_text[:200].strip()
        if not justification:
            justification = f"Unable to parse detailed justification for {factor.value}"

        return FactorScore(
            factor_name=factor,
            score=max(0.0, min(10.0, score)),
            confidence=max(0.0, min(1.0, confidence)),
            justification=justification,
            evidence_spans=[],
            agent_id=self.agent_id,
            metadata={"fallback_parsing": True}
        )

    async def analyze_single_factor(
        self,
        factor: FactorName,
        question_text: str,
        transcript_text: str
    ) -> FactorScore:
        """
        Convenience method to analyze a single factor.

        Args:
            factor: Factor to analyze
            question_text: Interview question
            transcript_text: Transcript as string

        Returns:
            FactorScore for the requested factor
        """
        if factor not in self.factors:
            raise ValueError(f"Agent not configured for factor: {factor.value}")

        return await self._analyze_factor(
            factor=factor,
            question_text=question_text,
            transcript_text=transcript_text
        )

    def get_supported_factors(self) -> List[str]:
        """
        Get list of factors this agent supports.

        Returns:
            List of factor names as strings
        """
        return [f.value for f in self.factors]

    def __repr__(self) -> str:
        """String representation of agent."""
        return (
            f"LLMAgent("
            f"id={self.agent_id}, "
            f"factors={[f.value for f in self.factors]}, "
            f"model={self.llm_client.model}"
            f")"
        )