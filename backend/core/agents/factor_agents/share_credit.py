"""
ShareCredit Factor Agent.

This agent evaluates the candidate's willingness to acknowledge others'
contributions and share credit for achievements. It assesses genuine
credit-sharing versus token mentions or excessive self-attribution.

Scoring Rubric:
- 8-10: Consistently acknowledges others' contributions with specific examples
- 6-7:  Mentions team effort and gives some credit to others
- 4-5:  Mixed - some team mentions but also self-focused claims
- 2-3:  Primarily self-attributing with minimal acknowledgment of others
- 0-1:  Exclusively claims personal credit, no recognition of team

The agent combines LLM-based analysis with rule-based pattern matching
to detect credit-sharing behaviors and team acknowledgment.
"""

import re
import time
import logging
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict

from backend.core.agents.llm_agent import LLMAgent
from backend.models.schemas import (
    AnalysisRequest,
    FactorScore,
    FactorName,
    EvidenceSpan,
    AgentResponse
)


logger = logging.getLogger(__name__)


class ShareCreditAgent(LLMAgent):
    """
    Agent for evaluating credit-sharing and team acknowledgment.

    This agent assesses how well candidates recognize and acknowledge
    the contributions of others, particularly in team settings.
    """

    # Credit-sharing patterns (positive indicators)
    CREDIT_PATTERNS = {
        'explicit_credit': [
            r'\b(?:thanks? to|credit (?:goes )?to|couldn\'?t have (?:done|achieved) (?:it )?without)\b',
            r'\b(?:with (?:the )?help (?:of|from)|helped by|supported by|assisted by)\b',
            r'\b(?:because of|due to|thanks to) (?:my )?(team|colleague|manager|mentor)\b',
            r'\b(?:they|he|she|colleague) (?:really )?(?:helped|contributed|made it possible)\b',
        ],
        'team_achievement': [
            r'\b(?:(?:our|the) team|we as a team|team effort|collective effort)\b',
            r'\b(?:we (?:all )?(?:worked|collaborated|achieved|accomplished|succeeded))\b',
            r'\b(?:together (?:we|with)|collaborative|jointly|combined efforts?)\b',
            r'\b(?:group achievement|shared success|team success|collective win)\b',
        ],
        'individual_acknowledgment': [
            r'\b(?:my (?:colleague|teammate|manager|mentor)|(?:a )?team member) (?:\w+ )?(?:suggested|helped|contributed|provided)\b',
            r'\b(?:one of|another) (?:my )?(?:colleague|teammate) (?:came up with|had the idea|figured out)\b',
            r'\b(?:learned|got help|received guidance|was mentored) (?:from|by)\b',
        ],
        'shared_responsibility': [
            r'\b(?:we (?:all )?(?:share|split|divide[d]?) (?:the )?(work|responsibility|tasks?))\b',
            r'\b(?:everyone (?:played|had) (?:a )?(?:role|part|contribution))\b',
            r'\b(?:it was a joint|combined|shared) (?:effort|project|initiative)\b',
        ]
    }

    # Solo/self-attribution patterns (negative indicators)
    SOLO_PATTERNS = {
        'exclusive_claims': [
            r'\bI (?:single-handedly|alone|by myself|personally|independently) (?:did|built|created|achieved|completed|solved)\b',
            r'\b(?:all|entirely|solely|only) (?:my|me)\b',
            r'\bI (?:was|am) (?:the )?(?:only one|sole person) (?:who|to)\b',
        ],
        'possessive_claims': [
            r'\b(?:my|I) (?:idea|concept|innovation|invention|solution|approach)\b(?! (?:was|came) (?:from|inspired))',
            r'\bI (?:came up with|invented|created|developed|designed) (?:the|this|that)\b',
        ],
    }

    # Pronoun patterns for analysis
    PRONOUN_PATTERNS = {
        'first_person_singular': r'\b(?:I|me|my|mine|myself)\b',
        'first_person_plural': r'\b(?:we|us|our|ours|ourselves)\b',
        'team_references': r'\b(?:team|colleague|teammates?|coworkers?|collaborators?)\b',
    }

    def __init__(self):
        """Initialize ShareCredit agent with factor-specific configuration."""
        super().__init__(
            agent_id="share_credit_agent",
            factors=[FactorName.SHARE_CREDIT],
            config={
                "model": "gpt-4o-mini",
                "temperature": 0.3,
                "max_tokens": 2000
            }
        )

        # Compile regex patterns for efficiency
        self._credit_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.CREDIT_PATTERNS.items()
        }

        self._solo_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.SOLO_PATTERNS.items()
        }

        self._pronoun_patterns_compiled = {
            name: re.compile(pattern, re.IGNORECASE)
            for name, pattern in self.PRONOUN_PATTERNS.items()
        }

        logger.info(f"Initialized {self.agent_id}")

    def _build_transcript_text(
        self,
        transcript: List,
        include_speaker: bool = False
    ) -> str:
        """Build transcript text from segments."""
        if include_speaker:
            return " ".join([
                f"{seg.speaker}: {seg.text}" for seg in transcript
            ])
        return " ".join([seg.text for seg in transcript])

    def _apply_rules(
        self,
        transcript_text: str,
        question_text: str
    ) -> FactorScore:
        """
        Apply rule-based credit-sharing detection.

        Args:
            transcript_text: Full transcript text
            question_text: Question text (unused, for consistency)

        Returns:
            FactorScore with rule-based analysis
        """
        evidence_spans = []
        metadata = defaultdict(int)

        # Detect credit-sharing patterns (positive)
        for category, patterns in self._credit_patterns_compiled.items():
            for pattern in patterns:
                for match in pattern.finditer(transcript_text):
                    span = EvidenceSpan(
                        text=match.group(0),
                        start_idx=match.start(),
                        end_idx=match.end(),
                        speaker="candidate"
                    )
                    evidence_spans.append(span)
                    metadata[f"{category}_count"] += 1

        # Detect solo/self-attribution patterns (negative)
        for category, patterns in self._solo_patterns_compiled.items():
            for pattern in patterns:
                for match in pattern.finditer(transcript_text):
                    span = EvidenceSpan(
                        text=match.group(0),
                        start_idx=match.start(),
                        end_idx=match.end(),
                        speaker="candidate"
                    )
                    evidence_spans.append(span)
                    metadata[f"{category}_count"] += 1

        # Analyze pronoun usage
        i_count = len(self._pronoun_patterns_compiled['first_person_singular'].findall(transcript_text))
        we_count = len(self._pronoun_patterns_compiled['first_person_plural'].findall(transcript_text))
        team_count = len(self._pronoun_patterns_compiled['team_references'].findall(transcript_text))

        metadata['i_count'] = i_count
        metadata['we_count'] = we_count
        metadata['team_references_count'] = team_count
        metadata['i_to_we_ratio'] = round(i_count / we_count, 2) if we_count > 0 else i_count

        # Calculate base score from credit patterns
        score = 5.0  # Start neutral

        # Positive adjustments for credit-sharing
        if metadata['explicit_credit_count'] > 0:
            score += min(metadata['explicit_credit_count'] * 1.5, 3.0)

        if metadata['individual_acknowledgment_count'] > 0:
            score += min(metadata['individual_acknowledgment_count'] * 1.0, 2.0)

        if metadata['team_achievement_count'] > 0:
            score += min(metadata['team_achievement_count'] * 0.5, 1.5)

        if metadata['shared_responsibility_count'] > 0:
            score += min(metadata['shared_responsibility_count'] * 0.5, 1.0)

        # Negative adjustments for solo patterns
        if metadata['exclusive_claims_count'] > 0:
            score -= metadata['exclusive_claims_count'] * 2.0

        if metadata['possessive_claims_count'] > 0:
            score -= min(metadata['possessive_claims_count'] * 1.0, 2.0)

        # Pronoun ratio adjustment
        if i_count > 0 and we_count > 0:
            ratio = i_count / we_count
            if ratio > 3:
                score -= 1.0
            elif ratio < 0.5:
                score += 0.5
        elif i_count > 5 and we_count == 0:
            score -= 1.5

        # Ensure score is in valid range
        score = max(0.0, min(10.0, score))

        # Build justification
        justification_parts = []
        if metadata['explicit_credit_count'] > 0:
            justification_parts.append(f"Credited others {metadata['explicit_credit_count']} times")
        if metadata['exclusive_claims_count'] > 0:
            justification_parts.append(f"Made {metadata['exclusive_claims_count']} exclusive claims")
        justification_parts.append(f"I/We ratio: {metadata['i_to_we_ratio']}")

        return FactorScore(
            factor_name=FactorName.SHARE_CREDIT,
            score=round(score, 2),
            confidence=0.7,  # Rule-based confidence
            justification="; ".join(justification_parts),
            evidence_spans=evidence_spans[:10],
            agent_id=self.agent_id,
            metadata=dict(metadata)
        )

    async def analyze(self, request_or_question, transcript: Optional[str] = None) -> AgentResponse:
        """
        Analyze transcript using hybrid LLM + rule-based approach.

        Args:
            request_or_question: Either an AnalysisRequest object or a question string
            transcript: Optional transcript string (required if first arg is a question string)

        Returns:
            AgentResponse with hybrid analysis results or dict for backward compatibility
        """
        # Handle both input formats for backward compatibility
        if isinstance(request_or_question, AnalysisRequest):
            request = request_or_question
        else:
            # Convert (question, transcript) to AnalysisRequest
            from backend.models.schemas import InterviewQuestion, TranscriptSegment
            question_text = request_or_question if len(request_or_question) >= 10 else request_or_question.ljust(10)
            transcript_text = transcript if transcript and transcript.strip() else "No response"
            request = AnalysisRequest(
                session_id="test_session",
                question=InterviewQuestion(
                    question_id="q1",
                    question_text=question_text,
                    factors_targeted=[FactorName.SHARE_CREDIT]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript_text
                )],
                factors_to_analyze=[FactorName.SHARE_CREDIT]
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
                # Weighted average: 60% LLM, 40% rules
                llm_weight = 0.6
                rule_weight = 0.4
                
                final_score = (llm_score.score * llm_weight) + (rule_score.score * rule_weight)
                
                # Adjust confidence based on agreement
                score_diff = abs(llm_score.score - rule_score.score)
                if score_diff <= 1.0:
                    final_confidence = min(llm_score.confidence + 0.1, 1.0)
                elif score_diff <= 2.0:
                    final_confidence = llm_score.confidence
                else:
                    final_confidence = max(llm_score.confidence - 0.15, 0.5)
                
                # Combine evidence
                all_evidence = (llm_score.evidence_spans or []) + (rule_score.evidence_spans or [])
                
                # Merge metadata
                merged_metadata = {
                    **rule_score.metadata,
                    'llm_score': llm_score.score,
                    'rule_score': rule_score.score,
                    'llm_weight': llm_weight,
                    'rule_weight': rule_weight,
                    'score_diff': round(score_diff, 2)
                }
                
                # Combined justification
                justification = f"LLM: {llm_score.justification} | Rules: {rule_score.justification}"
                
                merged_score = FactorScore(
                    factor_name=FactorName.SHARE_CREDIT,
                    score=round(final_score, 2),
                    confidence=round(final_confidence, 2),
                    justification=justification,
                    evidence_spans=all_evidence[:10],
                    agent_id=self.agent_id,
                    metadata=merged_metadata
                )
                factor_scores.append(merged_score)
            else:
                # Use rule-based only
                factor_scores.append(rule_score)

        except Exception as e:
            error_msg = f"ShareCredit analysis failed: {str(e)}"
            self.logger.error(error_msg, exc_info=True)

        # Create response
        processing_time = time.time() - start_time

        response = AgentResponse(
            agent_id=self.agent_id,
            agent_type="llm",
            factor_scores=factor_scores,
            execution_time_ms=processing_time * 1000,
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
