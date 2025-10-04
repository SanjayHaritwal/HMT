"""
Base abstract agent class for humility factor scoring.

All factor-specific agents inherit from this class, ensuring consistent
interface and shared utility methods for transcript processing and validation.
"""

import logging
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Optional, Any, Set
from datetime import datetime
import time

from backend.models.schemas import (
    FactorName,
    EvidenceSpan,
    FactorScore,
    AgentResponse,
    AnalysisRequest,
    TranscriptSegment
)


class BaseAgent(ABC):
    """
    Abstract base class for all humility scoring agents.

    Each agent is responsible for scoring one or more humility factors
    by analyzing interview transcripts. Agents can use LLM-based analysis,
    rule-based pattern matching, or hybrid approaches.

    Attributes:
        agent_id: Unique identifier for this agent instance
        agent_type: Type of agent (llm, rule_based, validator, ensemble)
        factors: List of factors this agent can score
        config: Configuration dictionary for agent behavior
        prompts: Loaded prompt templates for this agent
        logger: Logger instance for this agent
    """

    def __init__(
        self,
        agent_id: str,
        agent_type: str,
        factors: List[FactorName],
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the base agent.

        Args:
            agent_id: Unique identifier for this agent
            agent_type: Type of agent (llm/rule_based/validator/ensemble)
            factors: List of humility factors this agent scores
            config: Optional configuration dictionary
        """
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.factors = factors
        self.config = config or {}
        self.prompts: Dict[str, str] = {}

        # Set up logging
        self.logger = logging.getLogger(f"agent.{agent_id}")
        self.logger.setLevel(logging.INFO)

        # Create handler if not exists
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        self.logger.info(
            f"Initialized {self.agent_type} agent '{agent_id}' "
            f"for factors: {[f.value for f in factors]}"
        )

        # Load prompts during initialization
        try:
            self._load_prompts()
        except Exception as e:
            self.logger.error(f"Failed to load prompts: {e}")
            raise

    @abstractmethod
    def _load_prompts(self) -> None:
        """
        Load prompt templates from files.

        Each agent subclass must implement this to load its specific prompts
        from the prompts/ directory. Prompts should be stored in self.prompts dict.

        Raises:
            FileNotFoundError: If required prompt files are missing
            IOError: If prompt files cannot be read
        """
        pass

    @abstractmethod
    async def analyze(self, request: AnalysisRequest) -> AgentResponse:
        """
        Analyze a transcript and produce factor scores.

        This is the main entry point for agent analysis. Each subclass must
        implement its specific scoring logic here.

        Args:
            request: Analysis request containing transcript and question

        Returns:
            AgentResponse containing factor scores and metadata

        Raises:
            ValueError: If request is invalid
            RuntimeError: If analysis fails
        """
        pass

    def _load_prompt_file(self, file_path: str) -> str:
        """
        Load a single prompt file from disk.

        Args:
            file_path: Relative or absolute path to prompt file

        Returns:
            Contents of the prompt file

        Raises:
            FileNotFoundError: If file doesn't exist
            IOError: If file cannot be read
        """
        path = Path(file_path)

        # If relative path, make it relative to project root
        if not path.is_absolute():
            # Assume we're in backend/core/agents/, go up to project root
            project_root = Path(__file__).parent.parent.parent.parent
            path = project_root / file_path

        if not path.exists():
            raise FileNotFoundError(f"Prompt file not found: {path}")

        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.logger.debug(f"Loaded prompt from {path}")
            return content
        except Exception as e:
            raise IOError(f"Failed to read prompt file {path}: {e}")

    def _build_transcript_text(
        self,
        segments: List[TranscriptSegment],
        include_speaker: bool = True,
        separator: str = "\n"
    ) -> str:
        """
        Convert transcript segments into a single formatted string.

        Args:
            segments: List of transcript segments
            include_speaker: Whether to include speaker labels
            separator: String to join segments (default: newline)

        Returns:
            Formatted transcript string
        """
        if not segments:
            return ""

        if include_speaker:
            lines = [f"{seg.speaker}: {seg.text}" for seg in segments]
        else:
            lines = [seg.text for seg in segments]

        transcript = separator.join(lines)
        self.logger.debug(f"Built transcript text: {len(transcript)} characters")
        return transcript

    def _extract_evidence_spans(
        self,
        transcript_text: str,
        evidence_texts: List[str],
        max_spans: int = 10,
        fuzzy_match: bool = True
    ) -> List[EvidenceSpan]:
        """
        Extract evidence spans from transcript based on evidence text snippets.

        This method finds the positions of evidence texts in the full transcript
        and creates EvidenceSpan objects with proper indices.

        Args:
            transcript_text: Full transcript as a single string
            evidence_texts: List of text snippets to find in transcript
            max_spans: Maximum number of spans to return
            fuzzy_match: Allow partial/fuzzy matching if exact match fails

        Returns:
            List of EvidenceSpan objects with text and indices
        """
        spans: List[EvidenceSpan] = []
        seen_spans: Set[tuple] = set()  # Track (start, end) to avoid duplicates

        for evidence in evidence_texts:
            if not evidence or not evidence.strip():
                continue

            evidence = evidence.strip()

            # Try exact match first
            start_idx = transcript_text.find(evidence)

            # If exact match fails and fuzzy matching enabled, try case-insensitive
            if start_idx == -1 and fuzzy_match:
                start_idx = transcript_text.lower().find(evidence.lower())

            # If still not found and fuzzy matching enabled, try partial match
            if start_idx == -1 and fuzzy_match:
                # Try to find a substring (at least 50% of evidence text)
                min_length = max(10, len(evidence) // 2)
                for i in range(len(transcript_text) - min_length):
                    if transcript_text[i:i+len(evidence)].lower().startswith(
                        evidence[:min_length].lower()
                    ):
                        start_idx = i
                        # Adjust evidence to match what's actually in transcript
                        evidence = transcript_text[i:min(i+len(evidence), len(transcript_text))]
                        break

            if start_idx != -1:
                end_idx = start_idx + len(evidence)

                # Check for duplicates
                span_key = (start_idx, end_idx)
                if span_key in seen_spans:
                    continue

                seen_spans.add(span_key)

                try:
                    span = EvidenceSpan(
                        text=evidence,
                        start_idx=start_idx,
                        end_idx=end_idx
                    )
                    spans.append(span)
                    self.logger.debug(f"Found evidence span: {start_idx}-{end_idx}")
                except Exception as e:
                    self.logger.warning(f"Invalid evidence span: {e}")
                    continue
            else:
                self.logger.debug(f"Evidence not found in transcript: {evidence[:50]}...")

            # Stop if we've reached max spans
            if len(spans) >= max_spans:
                break

        return spans[:max_spans]

    def _validate_response(
        self,
        factor_scores: List[FactorScore],
        transcript_text: str
    ) -> List[FactorScore]:
        """
        Validate and clean factor scores.

        This method:
        1. Removes duplicate evidence spans
        2. Validates evidence spans exist in transcript
        3. Ensures scores are within valid ranges
        4. Limits evidence spans to max count

        Args:
            factor_scores: List of factor scores to validate
            transcript_text: Full transcript for validation

        Returns:
            Cleaned and validated list of factor scores
        """
        validated_scores: List[FactorScore] = []

        for score in factor_scores:
            try:
                # Validate score range
                if not (0.0 <= score.score <= 10.0):
                    self.logger.warning(
                        f"Score {score.score} out of range for {score.factor_name}, "
                        f"clamping to valid range"
                    )
                    score.score = max(0.0, min(10.0, score.score))

                # Validate confidence range
                if not (0.0 <= score.confidence <= 1.0):
                    self.logger.warning(
                        f"Confidence {score.confidence} out of range, clamping"
                    )
                    score.confidence = max(0.0, min(1.0, score.confidence))

                # Remove duplicate evidence spans
                unique_spans: List[EvidenceSpan] = []
                seen_spans: Set[tuple] = set()

                for span in score.evidence_spans:
                    span_key = (span.start_idx, span.end_idx, span.text)
                    if span_key not in seen_spans:
                        # Verify span exists in transcript
                        if (span.start_idx >= 0 and
                            span.end_idx <= len(transcript_text) and
                            span.start_idx < span.end_idx):
                            unique_spans.append(span)
                            seen_spans.add(span_key)
                        else:
                            self.logger.debug(
                                f"Invalid span indices: {span.start_idx}-{span.end_idx}"
                            )

                # Limit to max 10 evidence spans
                score.evidence_spans = unique_spans[:10]

                validated_scores.append(score)

            except Exception as e:
                self.logger.error(f"Error validating score for {score.factor_name}: {e}")
                continue

        self.logger.info(f"Validated {len(validated_scores)} factor scores")
        return validated_scores

    def _create_agent_response(
        self,
        factor_scores: List[FactorScore],
        execution_time_ms: float,
        error: Optional[str] = None
    ) -> AgentResponse:
        """
        Create an AgentResponse object with proper metadata.

        Args:
            factor_scores: List of factor scores produced
            execution_time_ms: Time taken for analysis in milliseconds
            error: Optional error message if analysis failed

        Returns:
            AgentResponse with all metadata
        """
        return AgentResponse(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            factor_scores=factor_scores,
            execution_time_ms=execution_time_ms,
            timestamp=datetime.utcnow(),
            error=error
        )

    async def _execute_with_timing(
        self,
        request: AnalysisRequest
    ) -> AgentResponse:
        """
        Execute analysis with automatic timing and error handling.

        This is a wrapper around the analyze() method that adds timing
        and error handling. Subclasses should call this from their analyze().

        Args:
            request: Analysis request

        Returns:
            AgentResponse with timing information
        """
        start_time = time.time()
        error_msg = None
        factor_scores = []

        try:
            # Call the subclass's implementation
            response = await self.analyze(request)
            factor_scores = response.factor_scores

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

    def _normalize_score(self, raw_score: float, min_val: float, max_val: float) -> float:
        """
        Normalize a raw score to 0-10 scale.

        Args:
            raw_score: Raw score value
            min_val: Minimum possible value
            max_val: Maximum possible value

        Returns:
            Normalized score between 0 and 10
        """
        if max_val == min_val:
            return 5.0  # Return middle value if no range

        normalized = ((raw_score - min_val) / (max_val - min_val)) * 10.0
        return max(0.0, min(10.0, normalized))

    def _contains_pattern(
        self,
        text: str,
        patterns: List[str],
        case_sensitive: bool = False
    ) -> tuple[bool, Optional[str]]:
        """
        Check if text contains any of the given patterns.

        Args:
            text: Text to search in
            patterns: List of regex patterns or literal strings
            case_sensitive: Whether matching should be case-sensitive

        Returns:
            Tuple of (match_found, matched_text)
        """
        flags = 0 if case_sensitive else re.IGNORECASE

        for pattern in patterns:
            try:
                match = re.search(pattern, text, flags)
                if match:
                    return True, match.group(0)
            except re.error:
                # If regex fails, try literal string match
                if case_sensitive:
                    if pattern in text:
                        return True, pattern
                else:
                    if pattern.lower() in text.lower():
                        return True, pattern

        return False, None

    def __repr__(self) -> str:
        """String representation of agent."""
        return (
            f"{self.__class__.__name__}("
            f"id={self.agent_id}, "
            f"type={self.agent_type}, "
            f"factors={[f.value for f in self.factors]}"
            f")"
        )
