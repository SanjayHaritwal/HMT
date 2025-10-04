"""
AdmitMistake factor-specific agent.

This agent scores the "Admit Mistake" humility factor, which measures
a candidate's willingness to acknowledge errors and take responsibility
without deflection or blame-shifting.

Uses hybrid approach: LLM analysis + rule-based pattern matching.
"""

import re
from typing import List, Dict, Optional, Any, Tuple
import time

from backend.core.agents.llm_agent import LLMAgent
from backend.services.llm.client import LLMClient
from backend.models.schemas import (
    FactorName,
    FactorScore,
    AgentResponse,
    AnalysisRequest,
    EvidenceSpan
)


class AdmitMistakeAgent(LLMAgent):
    """
    Agent specialized in scoring the AdmitMistake humility factor.

    This agent uses a hybrid approach:
    1. LLM-based semantic analysis for nuanced understanding
    2. Rule-based pattern matching for explicit admission/deflection detection
    3. Weighted merging of both analyses

    Patterns detected:
    - Admission: Direct acknowledgment of mistakes
    - Responsibility: Taking ownership without excuses
    - Deflection: Shifting blame or making excuses
    - Denial: Refusing to acknowledge errors
    """

    # Admission patterns (positive signals)
    ADMISSION_PATTERNS = [
        r"\bi\s+(was\s+)?wrong\b",
        r"\bmy\s+mistake\b",
        r"\bi\s+made\s+a\s+mistake\b",
        r"\bi\s+messed\s+up\b",
        r"\bi\s+screwed\s+up\b",
        r"\bi\s+erred\b",
        r"\bi\s+failed\s+(to\s+)?",
        r"\bthat\s+was\s+on\s+me\b",
        r"\bi\s+take\s+(full\s+)?responsibility\b",
        r"\bi\s+accept\s+responsibility\b",
        r"\bi\s+own\s+(that|it|this)\b",
        r"\bi\s+should\s+have\b",
        r"\bi\s+could\s+have\s+done\s+better\b",
        r"\bin\s+retrospect,?\s+i\b",
        r"\blooking\s+back,?\s+i\s+(should|could)\b",
        r"\bi\s+admit\b",
        r"\bi\s+acknowledge\b",
        r"\bi\s+didn't\s+handle\s+(that|it)\s+well\b",
        r"\bthat's\s+my\s+fault\b",
        r"\bi'm\s+to\s+blame\b",
        r"\bi\s+take\s+the\s+blame\b",
    ]

    # Deflection patterns (negative signals)
    DEFLECTION_PATTERNS = [
        r"\bbut\s+(they|he|she|the\s+team)\b",
        r"\bnot\s+(really\s+)?my\s+fault\b",
        r"\bif\s+(only\s+)?(they|he|she)\s+had\b",
        r"\bthe\s+circumstances\b",
        r"\bbeyond\s+my\s+control\b",
        r"\bi\s+had\s+no\s+choice\b",
        r"\banyone\s+would\s+have\b",
        r"\bit\s+wasn't\s+(really\s+)?me\b",
        r"\bthey\s+(should\s+have|didn't)\b",
        r"\bi\s+was\s+told\s+to\b",
        r"\bi\s+was\s+following\s+orders\b",
        r"\bnot\s+my\s+responsibility\b",
        r"\bblame\s+the\b",
        r"\bbecause\s+of\s+(them|him|her|management)\b",
        r"\bthey\s+made\s+me\b",
        r"\bi\s+warned\s+them\b",
        r"\bI\s+didn't\s+know\b.*\bshould\s+have\s+told\b",
    ]

    # Responsibility-taking patterns (strong positive signals)
    RESPONSIBILITY_PATTERNS = [
        r"\bi\s+take\s+(full\s+)?responsibility\b",
        r"\btotally\s+my\s+fault\b",
        r"\bcompletely\s+on\s+me\b",
        r"\bi\s+own\s+(this|that|it)\s+(mistake|error|failure)\b",
        r"\bthe\s+buck\s+stops\s+with\s+me\b",
        r"\bno\s+one\s+(else\s+)?to\s+blame\b",
        r"\bmy\s+decision,?\s+my\s+responsibility\b",
    ]

    # Denial patterns (strong negative signals)
    DENIAL_PATTERNS = [
        r"\bi\s+didn't\s+(do\s+)?(anything\s+)?wrong\b",
        r"\bnot\s+a\s+mistake\b",
        r"\bthere\s+was\s+no\s+(error|mistake)\b",
        r"\bi\s+refuse\s+to\s+(accept|admit)\b",
        r"\bi\s+stand\s+by\s+my\s+decision\b",
        r"\bnothing\s+i\s+would\s+change\b",
        r"\bperfectly\s+fine\b",
    ]

    def __init__(
        self,
        agent_id: str = "admit_mistake_agent",
        llm_client: Optional[LLMClient] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the AdmitMistake agent.

        Args:
            agent_id: Unique identifier for this agent
            llm_client: Optional LLM client (creates default if None)
            config: Optional configuration dictionary
        """
        # Set default config
        default_config = {
            "llm_weight": 0.6,  # Weight for LLM score
            "rule_weight": 0.4,  # Weight for rule-based score
            "min_confidence": 0.3,  # Minimum confidence threshold
            "model": "openai/gpt-4o-mini",  # OpenRouter format
            "temperature": 0.3,
        }

        # Merge with provided config
        merged_config = {**default_config, **(config or {})}

        # Initialize parent with AdmitMistake factor
        super().__init__(
            agent_id=agent_id,
            factors=[FactorName.ADMIT_MISTAKE],
            llm_client=llm_client,
            config=merged_config
        )

        # factor_prompts is already populated by parent's _load_prompts()
        # No need to reassign it here

        self.logger.info(
            f"Initialized AdmitMistake agent with "
            f"llm_weight={merged_config['llm_weight']}, "
            f"rule_weight={merged_config['rule_weight']}"
        )

    async def analyze(self, request_or_question, transcript: Optional[str] = None) -> AgentResponse:
        """
        Analyze transcript using hybrid LLM + rule-based approach.

        Process:
        1. Run LLM analysis (from parent class)
        2. Run rule-based pattern matching
        3. Merge both analyses with weighted average
        4. Return combined AgentResponse

        Args:
            request_or_question: Either an AnalysisRequest object or a question string
            transcript: Optional transcript string (required if first arg is a question string)

        Returns:
            AgentResponse with hybrid analysis results
        """
        # Handle both input formats for backward compatibility
        if isinstance(request_or_question, AnalysisRequest):
            request = request_or_question
        else:
            # Convert (question, transcript) to AnalysisRequest
            from backend.models.schemas import InterviewQuestion, TranscriptSegment
            # Ensure question meets minimum length requirement (10 chars)
            question_text = request_or_question if len(request_or_question) >= 10 else request_or_question.ljust(10)
            # Ensure transcript meets minimum length requirement (non-empty, non-whitespace)
            transcript_text = transcript if transcript and transcript.strip() else "No response"
            request = AnalysisRequest(
                session_id="test_session",
                question=InterviewQuestion(
                    question_id="q1",
                    question_text=question_text,
                    factors_targeted=[FactorName.ADMIT_MISTAKE]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript_text
                )],
                factors_to_analyze=[FactorName.ADMIT_MISTAKE]
            )

        start_time = time.time()
        factor_scores: List[FactorScore] = []
        error_msg: Optional[str] = None

        try:
            # Build transcript text
            transcript_text = self._build_transcript_text(
                request.transcript,
                include_speaker=True
            )

            # 1. Get LLM analysis (from parent class)
            llm_score: Optional[FactorScore] = None
            try:
                llm_response = await super().analyze(request)
                if llm_response.factor_scores:
                    llm_score = llm_response.factor_scores[0]
                    self.logger.info(
                        f"LLM analysis: score={llm_score.score:.2f}, "
                        f"confidence={llm_score.confidence:.2f}"
                    )
            except Exception as e:
                self.logger.warning(f"LLM analysis failed, using rule-based only: {e}")

            # 2. Get rule-based analysis
            rule_score = self._apply_rules(
                transcript_text=transcript_text,
                question_text=request.question.question_text
            )
            self.logger.info(
                f"Rule-based analysis: score={rule_score.score:.2f}, "
                f"confidence={rule_score.confidence:.2f}"
            )

            # 3. Merge analyses
            if llm_score:
                final_score = self._merge_analyses(
                    llm_score=llm_score,
                    rule_score=rule_score,
                    transcript_text=transcript_text
                )
            else:
                # Use rule-based only if LLM failed
                final_score = rule_score
                final_score.metadata = final_score.metadata or {}
                final_score.metadata["llm_failed"] = True

            factor_scores = [final_score]

            # Validate
            factor_scores = self._validate_response(factor_scores, transcript_text)

        except Exception as e:
            error_msg = f"Analysis failed: {str(e)}"
            self.logger.error(error_msg, exc_info=True)

        finally:
            execution_time_ms = (time.time() - start_time) * 1000

        response = self._create_agent_response(
            factor_scores=factor_scores,
            execution_time_ms=execution_time_ms,
            error=error_msg
        )

        # If called with simple (question, transcript) signature, return dict for backward compatibility
        if not isinstance(request_or_question, AnalysisRequest):
            if response.factor_scores:
                return {
                    'score': response.factor_scores[0].score,
                    'confidence': response.factor_scores[0].confidence,
                    'justification': response.factor_scores[0].justification,
                    'evidence': [{'text': e.text, 'start': e.start_idx, 'end': e.end_idx}
                                for e in response.factor_scores[0].evidence_spans],
                    'metadata': response.factor_scores[0].metadata
                }
            else:
                return {'score': 5.0, 'confidence': 0.0, 'justification': 'Analysis failed', 'evidence': [], 'metadata': {}}

        return response

    def _apply_rules(
        self,
        transcript_text: str,
        question_text: str
    ) -> FactorScore:
        """
        Apply rule-based pattern matching to score transcript.

        Scoring logic:
        - Start at 5.0 (neutral)
        - +1.0 per admission pattern (max +3.0)
        - +1.5 per responsibility pattern (max +3.0)
        - -1.5 per deflection pattern (max -3.0)
        - -2.0 per denial pattern (max -3.0)
        - Clamp to 0-10 range

        Args:
            transcript_text: Full transcript as string
            question_text: The interview question

        Returns:
            FactorScore based on rule matching
        """
        # Find all pattern matches
        admission_matches = self._find_patterns(
            transcript_text,
            self.ADMISSION_PATTERNS,
            "admission"
        )

        responsibility_matches = self._find_patterns(
            transcript_text,
            self.RESPONSIBILITY_PATTERNS,
            "responsibility"
        )

        deflection_matches = self._find_patterns(
            transcript_text,
            self.DEFLECTION_PATTERNS,
            "deflection"
        )

        denial_matches = self._find_patterns(
            transcript_text,
            self.DENIAL_PATTERNS,
            "denial"
        )

        # Count matches
        admission_count = len(admission_matches)
        responsibility_count = len(responsibility_matches)
        deflection_count = len(deflection_matches)
        denial_count = len(denial_matches)

        self.logger.debug(
            f"Pattern matches - admissions: {admission_count}, "
            f"responsibility: {responsibility_count}, "
            f"deflections: {deflection_count}, "
            f"denials: {denial_count}"
        )

        # Calculate score
        base_score = 5.0

        # Add points for positive signals
        admission_boost = min(3.0, admission_count * 1.0)
        responsibility_boost = min(3.0, responsibility_count * 1.5)

        # Subtract points for negative signals
        deflection_penalty = min(3.0, deflection_count * 1.5)
        denial_penalty = min(3.0, denial_count * 2.0)

        # Final score
        raw_score = base_score + admission_boost + responsibility_boost - deflection_penalty - denial_penalty
        score = max(0.0, min(10.0, raw_score))

        # Calculate confidence based on evidence strength
        total_matches = admission_count + responsibility_count + deflection_count + denial_count
        if total_matches == 0:
            confidence = 0.3  # Low confidence with no matches
        elif total_matches >= 5:
            confidence = 0.9  # High confidence with many matches
        else:
            confidence = 0.5 + (total_matches * 0.1)

        # Generate justification
        justification = self._generate_rule_justification(
            admission_count=admission_count,
            responsibility_count=responsibility_count,
            deflection_count=deflection_count,
            denial_count=denial_count,
            score=score
        )

        # Collect all evidence spans
        all_matches = (
            admission_matches +
            responsibility_matches +
            deflection_matches +
            denial_matches
        )

        # Extract evidence spans
        evidence_texts = [match[0] for match in all_matches[:10]]  # Limit to 10
        evidence_spans = self._extract_evidence_spans(
            transcript_text=transcript_text,
            evidence_texts=evidence_texts,
            max_spans=10,
            fuzzy_match=True
        )

        return FactorScore(
            factor_name=FactorName.ADMIT_MISTAKE,
            score=score,
            confidence=confidence,
            justification=justification,
            evidence_spans=evidence_spans,
            agent_id=self.agent_id,
            metadata={
                "analysis_type": "rule_based",
                "admission_count": admission_count,
                "responsibility_count": responsibility_count,
                "deflection_count": deflection_count,
                "denial_count": denial_count,
                "total_pattern_matches": total_matches,
                "admission_boost": admission_boost,
                "responsibility_boost": responsibility_boost,
                "deflection_penalty": deflection_penalty,
                "denial_penalty": denial_penalty,
            }
        )

    def _find_patterns(
        self,
        text: str,
        patterns: List[str],
        pattern_type: str
    ) -> List[Tuple[str, int, int]]:
        """
        Find all matches for a list of patterns in text.

        Args:
            text: Text to search in
            patterns: List of regex patterns
            pattern_type: Type label for logging

        Returns:
            List of (matched_text, start_idx, end_idx) tuples
        """
        matches: List[Tuple[str, int, int]] = []

        for pattern in patterns:
            try:
                for match in re.finditer(pattern, text, re.IGNORECASE):
                    matched_text = match.group(0)
                    start_idx = match.start()
                    end_idx = match.end()
                    matches.append((matched_text, start_idx, end_idx))
                    self.logger.debug(
                        f"Found {pattern_type} pattern: '{matched_text}' at {start_idx}-{end_idx}"
                    )
            except re.error as e:
                self.logger.warning(f"Invalid regex pattern '{pattern}': {e}")

        return matches

    def _generate_rule_justification(
        self,
        admission_count: int,
        responsibility_count: int,
        deflection_count: int,
        denial_count: int,
        score: float
    ) -> str:
        """
        Generate human-readable justification for rule-based score.

        Args:
            admission_count: Number of admission patterns found
            responsibility_count: Number of responsibility patterns found
            deflection_count: Number of deflection patterns found
            denial_count: Number of denial patterns found
            score: Final calculated score

        Returns:
            Justification string (max 200 chars)
        """
        parts = []

        # Positive signals
        if admission_count > 0:
            parts.append(f"{admission_count} admission(s)")
        if responsibility_count > 0:
            parts.append(f"{responsibility_count} responsibility statement(s)")

        # Negative signals
        if deflection_count > 0:
            parts.append(f"{deflection_count} deflection(s)")
        if denial_count > 0:
            parts.append(f"{denial_count} denial(s)")

        if not parts:
            justification = "No clear admission or deflection patterns detected."
        else:
            justification = f"Detected: {', '.join(parts)}."

        # Add score interpretation
        if score >= 7.5:
            justification += " Strong mistake acknowledgment."
        elif score >= 5.0:
            justification += " Moderate mistake acknowledgment."
        else:
            justification += " Limited mistake acknowledgment."

        # Truncate to 200 chars
        return justification[:200]

    def _merge_analyses(
        self,
        llm_score: FactorScore,
        rule_score: FactorScore,
        transcript_text: str
    ) -> FactorScore:
        """
        Merge LLM and rule-based analyses using weighted average.

        Args:
            llm_score: Score from LLM analysis
            rule_score: Score from rule-based analysis
            transcript_text: Full transcript for validation

        Returns:
            Merged FactorScore
        """
        llm_weight = self.config.get("llm_weight", 0.6)
        rule_weight = self.config.get("rule_weight", 0.4)

        # Weighted average for score
        merged_score = (llm_score.score * llm_weight) + (rule_score.score * rule_weight)

        # Weighted average for confidence
        merged_confidence = (llm_score.confidence * llm_weight) + (rule_score.confidence * rule_weight)

        # Merge justifications
        merged_justification = f"LLM: {llm_score.justification[:80]}; Rule: {rule_score.justification[:80]}"
        if len(merged_justification) > 200:
            merged_justification = merged_justification[:197] + "..."

        # Merge evidence spans (combine both, remove duplicates)
        combined_evidence = llm_score.evidence_spans + rule_score.evidence_spans

        # Remove duplicate evidence
        seen_spans = set()
        unique_evidence = []
        for span in combined_evidence:
            span_key = (span.start_idx, span.end_idx)
            if span_key not in seen_spans:
                seen_spans.add(span_key)
                unique_evidence.append(span)

        # Limit to 10 spans
        unique_evidence = unique_evidence[:10]

        # Merge metadata
        merged_metadata = {
            "analysis_type": "hybrid",
            "llm_weight": llm_weight,
            "rule_weight": rule_weight,
            "llm_score": llm_score.score,
            "rule_score": rule_score.score,
            "llm_confidence": llm_score.confidence,
            "rule_confidence": rule_score.confidence,
            **(rule_score.metadata or {}),  # Include rule-based counts
        }

        self.logger.info(
            f"Merged analysis: LLM={llm_score.score:.2f} (w={llm_weight}), "
            f"Rule={rule_score.score:.2f} (w={rule_weight}), "
            f"Final={merged_score:.2f}"
        )

        return FactorScore(
            factor_name=FactorName.ADMIT_MISTAKE,
            score=merged_score,
            confidence=merged_confidence,
            justification=merged_justification,
            evidence_spans=unique_evidence,
            agent_id=self.agent_id,
            metadata=merged_metadata
        )

    def __repr__(self) -> str:
        """String representation of agent."""
        return (
            f"AdmitMistakeAgent("
            f"id={self.agent_id}, "
            f"llm_weight={self.config.get('llm_weight', 0.6)}, "
            f"rule_weight={self.config.get('rule_weight', 0.4)}"
            f")"
        )
