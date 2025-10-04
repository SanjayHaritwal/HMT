"""
BlameShift Factor Agent.

This agent detects blame-shifting and deflection of responsibility, serving as
a NEGATIVE indicator for humility. The scoring is INVERTED - high blame-shifting
detection results in LOW humility scores.

Scoring Rubric (INVERTED):
- 8-10: Takes full accountability, no blame-shifting
- 6-7:  Mostly accountable with minimal external attribution
- 4-5:  Mixed - some accountability but also blames others/circumstances
- 2-3:  Frequent blame-shifting, minimal ownership
- 0-1:  Constant deflection, refuses accountability

The agent distinguishes between:
- Legitimate external factors vs excuse-making
- Shared responsibility vs blame deflection
- Context acknowledgment vs avoiding ownership

The agent combines LLM-based analysis with rule-based pattern matching
to detect accountability and blame-shifting behaviors.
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


class BlameShiftAgent(LLMAgent):
    """
    Agent for detecting blame-shifting and lack of accountability (negative indicator).

    This agent identifies deflection of responsibility, excuse-making,
    and failure to own mistakes or problems.
    """

    # Blame-shifting patterns (negative indicators - inverted scoring)
    BLAME_PATTERNS = {
        'direct_blame': [
            r'\b(?:their|his|her) fault\b',
            r'\b(?:they|he|she) (?:messed up|screwed up|failed|dropped the ball)\b',
            r'\b(?:because of|due to|thanks to) (?:them|him|her|the team)\b',
            r'\b(?:they|he|she) (?:should have|didn\'?t|failed to)\b',
        ],
        'circumstantial_blame': [
            r'\b(?:situation was|circumstances were) (?:impossible|unfair|hopeless|terrible)\b',
            r'\b(?:no way|impossible|couldn\'?t) (?:to|for me to) (?:succeed|win|achieve)\b',
            r'\b(?:set up to fail|doomed|rigged against)\b',
            r'\b(?:bad|terrible|impossible|unfair) (?:timing|luck|circumstances|situation)\b',
        ],
        'responsibility_deflection': [
            r'\b(?:not (?:my|really my)|wasn\'?t my) (?:responsibility|fault|job|role|problem)\b',
            r'\b(?:I )?(?:wasn\'?t|never) (?:told|informed|given|assigned|asked|trained)\b',
            r'\b(?:nobody|no one) (?:told|informed|taught|showed) (?:me|us)\b',
            r'\b(?:out of (?:my )?(?:control|hands)|beyond (?:my )?control)\b',
        ],
        'excuse_making': [
            r'\b(?:I|we) (?:had no choice|couldn\'?t help it|had to)\b',
            r'\b(?:what was I|how was I) (?:supposed to|meant to)\b',
            r'\b(?:if only|if (?:they|he|she|the team)) (?:had|did|would have)\b',
            r'\b(?:wasn\'?t given|didn\'?t have) (?:enough|sufficient) (?:time|resources|support|information)\b',
        ],
        'victim_mentality': [
            r'\b(?:always|everyone) (?:picks on|blames|targets) (?:me|us)\b',
            r'\b(?:unfairly|unjustly) (?:blamed|criticized|treated|targeted)\b',
            r'\b(?:scapegoat|fall guy|threw me under the bus)\b',
            r'\b(?:everyone else (?:gets|has)|why (?:do I|am I))\b',
        ]
    }

    # Accountability patterns (positive indicators - increase score)
    ACCOUNTABILITY_PATTERNS = {
        'ownership_statements': [
            r'\b(?:my|I take|I accept) (?:responsibility|fault|accountability)\b',
            r'\b(?:I )?(?:should have|could have|ought to have|needed to)\b',
            r'\b(?:my mistake|I messed up|I was wrong|I failed|I dropped the ball)\b',
            r'\b(?:I|that\'?s) on me\b',
        ],
        'proactive_accountability': [
            r'\b(?:I )?(?:own this|take ownership|accept accountability)\b',
            r'\b(?:I\'?ll|I will) (?:fix|correct|address|handle) (?:this|it|the (?:issue|problem|mistake))\b',
            r'\b(?:my|I take) (?:full )?(?:responsibility|ownership|accountability) (?:for|of)\b',
            r'\b(?:no (?:excuses|one else to blame)|the buck stops (?:here|with me))\b',
        ],
        'learning_from_failure': [
            r'\b(?:I )?(?:learned|grew|improved) (?:from (?:this|that|my))\b',
            r'\b(?:taught me|showed me|made me realize)\b',
            r'\b(?:next time|going forward|in the future) (?:I will|I\'?ll|I\'?d)\b',
        ],
        'shared_responsibility': [
            r'\b(?:we|I|the team) (?:all|collectively|together) (?:share|own|bear) (?:responsibility|accountability)\b',
            r'\b(?:part|my share) (?:of (?:the )?(?:responsibility|blame|accountability))\b',
            r'\b(?:could (?:all )?have done better|we all contributed)\b',
        ]
    }

    def __init__(self):
        """Initialize BlameShift agent with factor-specific configuration."""
        super().__init__(
            agent_id="blame_shift_agent",
            factors=[FactorName.BLAME_SHIFT],
            config={
                "model": "gpt-4o-mini",
                "temperature": 0.3,
                "max_tokens": 2000
            }
        )

        # Compile regex patterns for efficiency
        self._blame_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.BLAME_PATTERNS.items()
        }

        self._accountability_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.ACCOUNTABILITY_PATTERNS.items()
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

    def _extract_blame_targets(self, text: str, metadata: Dict[str, Any]) -> List[str]:
        """
        Extract who/what is being blamed.

        Args:
            text: Transcript text
            metadata: Detection metadata

        Returns:
            List of blame targets
        """
        targets = []

        # Look for patterns like "they/he/she/team/manager failed/messed up"
        target_patterns = [
            r'\b(they|he|she|the team|my manager|my colleague|management|leadership)\b',
            r'\b(the (?:system|process|environment|culture|company))\b',
            r'\b(circumstances|situation|timing|luck)\b',
        ]

        for pattern in target_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                target = match.group(1).strip()
                if target and target not in targets:
                    targets.append(target)

        return targets[:5]  # Limit to 5 targets

    def _analyze_accountability(
        self,
        transcript_text: str
    ) -> Tuple[List[EvidenceSpan], Dict[str, Any]]:
        """
        Analyze accountability vs blame-shifting.

        Args:
            transcript_text: Full transcript text

        Returns:
            Tuple of (evidence_spans, metadata)
        """
        evidence_spans = []
        metadata = defaultdict(int)

        # Detect blame patterns
        for category, patterns in self._blame_patterns_compiled.items():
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

        # Detect accountability patterns
        for category, patterns in self._accountability_patterns_compiled.items():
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

        # Calculate totals
        metadata['total_blame_instances'] = sum([
            metadata.get('direct_blame_count', 0),
            metadata.get('circumstantial_blame_count', 0),
            metadata.get('responsibility_deflection_count', 0),
            metadata.get('excuse_making_count', 0),
            metadata.get('victim_mentality_count', 0)
        ])

        metadata['total_accountability_instances'] = sum([
            metadata.get('ownership_statements_count', 0),
            metadata.get('proactive_accountability_count', 0),
            metadata.get('learning_from_failure_count', 0),
            metadata.get('shared_responsibility_count', 0)
        ])

        # Extract blame targets
        blame_targets = self._extract_blame_targets(transcript_text, metadata)
        metadata['blame_targets'] = blame_targets
        metadata['blame_targets_count'] = len(blame_targets)

        # Accountability ratio
        if metadata['total_accountability_instances'] > 0:
            metadata['blame_to_accountability_ratio'] = round(
                metadata['total_blame_instances'] / metadata['total_accountability_instances'],
                2
            )
        else:
            metadata['blame_to_accountability_ratio'] = metadata['total_blame_instances']

        return evidence_spans, dict(metadata)

    def _apply_rules(
        self,
        transcript_text: str,
        question_text: str
    ) -> FactorScore:
        """
        Apply rule-based blame-shifting detection with INVERTED scoring.

        Args:
            transcript_text: Full transcript text
            question_text: Question text (unused, for consistency)

        Returns:
            FactorScore with rule-based analysis (INVERTED - high blame = low score)
        """
        # Analyze accountability
        evidence_spans, metadata = self._analyze_accountability(transcript_text)

        # INVERTED SCORING: Start high (accountable), reduce for blame
        score = 10.0  # Start assuming accountability

        # Deduct for blame-shifting (severe penalties)
        if metadata.get('direct_blame_count', 0) > 0:
            score -= metadata['direct_blame_count'] * 2.5  # Severe

        if metadata.get('circumstantial_blame_count', 0) > 0:
            score -= metadata['circumstantial_blame_count'] * 2.0

        if metadata.get('responsibility_deflection_count', 0) > 0:
            score -= metadata['responsibility_deflection_count'] * 2.5  # Severe

        if metadata.get('excuse_making_count', 0) > 0:
            score -= metadata['excuse_making_count'] * 1.5

        if metadata.get('victim_mentality_count', 0) > 0:
            score -= metadata['victim_mentality_count'] * 3.0  # Very severe

        # Add back for accountability (reduces blame penalty)
        if metadata.get('ownership_statements_count', 0) > 0:
            score += min(metadata['ownership_statements_count'] * 1.5, 3.0)

        if metadata.get('proactive_accountability_count', 0) > 0:
            score += min(metadata['proactive_accountability_count'] * 1.0, 2.0)

        if metadata.get('learning_from_failure_count', 0) > 0:
            score += min(metadata['learning_from_failure_count'] * 0.5, 1.5)

        if metadata.get('shared_responsibility_count', 0) > 0:
            score += min(metadata['shared_responsibility_count'] * 0.5, 1.0)

        # Ensure score is in valid range
        score = max(0.0, min(10.0, score))

        # Build justification
        justification_parts = []

        if metadata.get('total_blame_instances', 0) == 0:
            justification_parts.append("No blame-shifting detected")
        else:
            if metadata.get('direct_blame_count', 0) > 0:
                justification_parts.append(
                    f"Direct blame: {metadata['direct_blame_count']}"
                )

            if metadata.get('responsibility_deflection_count', 0) > 0:
                justification_parts.append(
                    f"Deflection: {metadata['responsibility_deflection_count']}"
                )

            if metadata.get('victim_mentality_count', 0) > 0:
                justification_parts.append(
                    f"Victim mentality: {metadata['victim_mentality_count']}"
                )

        if metadata.get('total_accountability_instances', 0) > 0:
            justification_parts.append(
                f"Accountability statements: {metadata['total_accountability_instances']}"
            )

        if metadata.get('blame_targets_count', 0) > 0:
            justification_parts.append(
                f"Targets: {', '.join(metadata.get('blame_targets', []))}"
            )

        logger.debug(
            f"Rule-based BlameShift score: {score:.2f} (INVERTED) "
            f"(blame: {metadata['total_blame_instances']}, "
            f"accountability: {metadata['total_accountability_instances']})"
        )

        return FactorScore(
            factor_name=FactorName.BLAME_SHIFT,
            score=round(score, 2),
            confidence=0.7,
            justification="; ".join(justification_parts) if justification_parts else "No significant patterns",
            evidence_spans=evidence_spans[:10],
            agent_id=self.agent_id,
            metadata=metadata
        )

    async def analyze(self, request_or_question, transcript: Optional[str] = None) -> AgentResponse:
        """
        Analyze transcript using hybrid LLM + rule-based approach with INVERTED scoring.

        Args:
            request_or_question: Either an AnalysisRequest object or a question string
            transcript: Optional transcript string (required if first arg is a question string)

        Returns:
            AgentResponse with hybrid analysis results (INVERTED scores)
        """
        # Handle both input formats for backward compatibility
        if isinstance(request_or_question, AnalysisRequest):
            request = request_or_question
        else:
            # Convert (question, transcript) to AnalysisRequest
            from backend.models.schemas import InterviewQuestion, TranscriptSegment
            request = AnalysisRequest(
                session_id="test_session",
                question=InterviewQuestion(
                    question_id="q1",
                    question_text=request_or_question,
                    factors_targeted=[FactorName.BLAME_SHIFT]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript or ""
                )],
                factors_to_analyze=[FactorName.BLAME_SHIFT]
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

            # 2. Get rule-based analysis (already inverted)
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

                # Combined justification with accountability assessment (INVERTED)
                if final_score >= 8:
                    assessment = "Full accountability, no blame-shifting (HIGH humility)"
                elif final_score >= 6:
                    assessment = "Mostly accountable, minimal blame"
                elif final_score >= 4:
                    assessment = "Mixed accountability and blame"
                elif final_score >= 2:
                    assessment = "Frequent blame-shifting (LOW humility)"
                else:
                    assessment = "Constant deflection, no accountability (VERY LOW humility)"

                justification = f"LLM: {llm_score.justification} | Rules: {rule_score.justification} | {assessment}"

                merged_score = FactorScore(
                    factor_name=FactorName.BLAME_SHIFT,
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
            error_msg = f"BlameShift analysis failed: {str(e)}"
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
