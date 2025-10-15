"""
BragFlag Factor Agent.

This agent detects excessive self-promotion and bragging behavior, serving as
a NEGATIVE indicator for humility. The scoring is INVERTED - high bragging
detection results in LOW humility scores.

Scoring Rubric (INVERTED):
- 8-10: No bragging detected, modest and factual about achievements
- 6-7:  Minimal self-promotion, mostly appropriate confidence
- 4-5:  Moderate bragging, noticeable self-aggrandizement
- 2-3:  Excessive bragging, frequent superiority claims
- 0-1:  Extreme self-promotion, arrogant and boastful throughout

The agent distinguishes between:
- Legitimate accomplishments stated factually vs unnecessary boasting
- Healthy confidence vs arrogance
- Context-appropriate pride vs excessive self-promotion

The agent combines LLM-based analysis with rule-based pattern matching
to detect bragging behaviors and humble brags.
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


class BragFlagAgent(LLMAgent):
    """
    Agent for detecting bragging and excessive self-promotion (negative indicator).

    This agent identifies self-aggrandizing behavior, superiority claims,
    and humble brags that indicate low humility.
    """

    # EXTREME bragging patterns (HIGHEST priority - strongest detection)
    EXTREME_BRAG_PATTERNS = [
        # Direct extreme claims (25 patterns) - EXPANDED
        r'\bI\'?m\s+(?:the\s+)?best\b',
        r'\bI\'?m\s+the\s+(?:smartest|greatest|top|finest)\b',
        r'\bI\'?m\s+(?:the\s+)?most\s+(?:skilled|talented|experienced|capable|competent|qualified)\b',  # NEW
        r'\bI\'?m\s+(?:probably|likely|arguably)\s+the\s+best\b',  # NEW
        r'\bmost\s+(?:skilled|talented)\s+\w+\s+on\s+(?:this\s+)?(?:the\s+)?team\b',  # NEW: "most skilled engineer on this team"
        r'\balways\s+been\s+(?:the\s+)?best\b',
        r'\b(?:nobody|no\s+one)\s+(?:is\s+)?(?:better|smarter)\s+than\s+(?:me|I\s+am)\b',
        r'\bI\'?m\s+(?:way\s+)?(?:better|smarter|faster)\s+than\s+(?:everyone|anyone|others)\b',
        r'\bI\s+(?:always\s+)?(?:dominate|crush|destroy|beat)\s+(?:everyone|the\s+competition)\b',
        r'\b(?:leagues?|miles?)\s+ahead\s+of\s+(?:everyone|the\s+competition|others)\b',
        r'\bI\'?m\s+(?:the\s+)?(?:only\s+one|sole\s+person)\s+(?:who\s+)?(?:can|could)\b',
        r'\bno\s+one\s+(?:else\s+)?(?:comes|is)\s+close\b',
        r'\bI\s+(?:single-handedly\s+)?(?:revolutionized|transformed|dominated|crushed)\b',
        r'\b(?:I\'?m|considered)\s+(?:a\s+)?(?:legend|genius|prodigy|phenomenon)\b',
        r'\beveryone\s+(?:knows|agrees|says)\s+I\'?m\s+the\s+best\b',
        r'\bI\s+(?:always\s+)?(?:win|succeed|excel)\b',
        r'\bI\'?ve\s+never\s+(?:failed|lost|been\s+wrong)\b',
        r'\bmy\s+(?:unmatched|unparalleled|superior|extraordinary)\s+(?:skills?|abilities|talent)\b',
        r'\bI\s+(?:completely|totally)\s+(?:dominated|nailed|crushed|smashed)\b',
        r'\bperfect\s+(?:record|track\s+record|execution|performance)\b',
        r'\bI\'?m\s+(?:widely|universally)\s+(?:recognized|known)\s+as\s+the\s+best\b',
        r'\b(?:far|way)\s+(?:superior|better)\s+than\b',
        r'\bhead\s+and\s+shoulders\s+above\b',
        r'\bsignificantly\s+superior\s+to\b',  # NEW: "significantly superior to my peers"
        r'\b(?:my\s+)?(?:technical\s+)?(?:abilities|skills)\s+(?:are\s+)?(?:significantly\s+)?superior\b',  # NEW
    ]

    # Bragging patterns (negative indicators - inverted scoring)
    BRAG_PATTERNS = {
        'superlatives_excessive': [
            r'\bI\'?m (?:the )?(?:best|top|greatest|finest|most (?:talented|skilled|experienced))\b',
            r'\b(?:my|I) (?:exceptional|outstanding|unmatched|unparalleled|superior|extraordinary) (?:skills?|abilities|performance)\b',
            r'\b(?:absolutely|truly|undeniably) (?:the )?(?:best|greatest|top) (?:at|in)\b',
            r'\b(?:world(?:-| )class|industry(?:-| )leading|cutting(?:-| )edge) (?:expert|professional|talent)\b',
        ],
        'superiority_claims': [
            r'\b(?:I\'?m|I (?:was|am)) (?:the )?only (?:one|person) (?:who )?(?:could|can|did|does)\b',
            r'\b(?:nobody|no one) (?:else )?(?:could|can) (?:do|achieve|accomplish) (?:what|this|it)\b',
            r'\b(?:far|much|way) (?:better|superior|ahead) (?:than|of) (?:anyone|everyone|others|(?:my )?(?:peers|colleagues))\b',
            r'\b(?:leagues? ahead|head and shoulders above|in a different league)\b',
        ],
        'self_aggrandizement': [
            r'\bI (?:single-handedly )?(?:revolutionized|transformed|dominated|crushed|destroyed)\b',
            r'\b(?:my|I) (?:groundbreaking|game-changing|revolutionary|unprecedented) (?:work|achievement|contribution)\b',
            r'\b(?:I\'?m|considered) (?:a )?(?:legend|genius|prodigy|phenomenon|star) (?:in|at)\b',
            r'\b(?:everyone|people) (?:was|were) (?:amazed|impressed|blown away|in awe) (?:by|at) (?:my|me)\b',
        ],
        'humble_brags': [
            r'\bI (?:hate|dislike) (?:being|that I\'?m) (?:so|too|this) (?:good|talented|skilled|smart)\b',
            r'\b(?:burden|curse|problem) (?:of )?(?:being|that I\'?m) (?:the )?(?:best|so good|talented)\b',
            r'\b(?:can\'?t help|sorry (?:for )?being) (?:so|too) (?:good|talented|successful|smart)\b',
            r'\b(?:modest(?:ly)? speaking|not to brag(?: but)?|don\'?t mean to boast)\b(?:.*?)(?:but|however|though)',
        ],
        'comparison_bragging': [
            r'\b(?:unlike|while) (?:others|everyone else|most people)\b(?:.*?)(?:I (?:managed|succeeded|achieved|accomplished))',
            r'\b(?:where others (?:failed|struggled|couldn\'?t))\b(?:.*?)(?:I (?:succeeded|managed|could|did))',
            r'\bI\'?m (?:not like|different from|unlike) (?:other|most) (?:people|professionals|engineers|developers)\b',
        ],
        'achievement_exaggeration': [
            r'\b(?:my )?(?:incredible|phenomenal|mind-blowing|unbelievable|insane) (?:success|achievement|results?|performance)\b',
            r'\b(?:I )?(?:completely|totally|absolutely|utterly) (?:dominated|nailed|crushed|smashed|destroyed)\b',
            r'\b(?:perfect|flawless|impeccable|faultless) (?:execution|performance|record|track record)\b',
        ]
    }

    # Modest patterns (positive indicators - reduce bragging score)
    MODEST_PATTERNS = {
        'appropriate_confidence': [
            r'\bI (?:believe|think|feel) I (?:did|performed|contributed) (?:well|effectively|successfully)\b',
            r'\b(?:proud of|satisfied with|happy about) (?:the|my) (?:results?|outcome|work|contribution)\b',
            r'\b(?:I|we) (?:achieved|accomplished|completed|delivered) (?:the|our) (?:goals?|objectives?|targets?)\b',
        ],
        'balanced_self_assessment': [
            r'\b(?:I|we) (?:did|performed) (?:well|effectively) (?:in|on|with) (?:some|certain) (?:areas|aspects)\b',
            r'\b(?:one of (?:my )?strengths?|good at) (?:is|was|includes?)\b',
            r'\b(?:I )?(?:have|possess) (?:some )?(?:experience|expertise|skills?) (?:in|with)\b',
        ],
        'contextual_achievement': [
            r'\b(?:fortunate|lucky) (?:to|that|enough)\b',
            r'\b(?:right (?:place|time)|good opportunity|circumstances allowed)\b',
            r'\b(?:helped by|supported by|enabled by) (?:the )?(team|colleagues|environment)\b',
        ]
    }

    def __init__(self):
        """Initialize BragFlag agent with factor-specific configuration."""
        super().__init__(
            agent_id="brag_flag_agent",
            factors=[FactorName.BRAG_FLAG],
            config={
                "model": "gpt-5-mini",
                "temperature": 0.3,
                "max_tokens": 2000
            }
        )

        # Compile regex patterns for efficiency
        self._extreme_brag_compiled = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in self.EXTREME_BRAG_PATTERNS
        ]

        self._brag_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.BRAG_PATTERNS.items()
        }

        self._modest_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.MODEST_PATTERNS.items()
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

    def _calculate_bragging_intensity(self, metadata: Dict[str, Any]) -> float:
        """
        Calculate overall bragging intensity from detected patterns.

        Args:
            metadata: Detection metadata

        Returns:
            Intensity score (0-10, higher = more bragging)
        """
        intensity = 0.0

        # Weight different types of bragging
        if metadata.get('superlatives_excessive_count', 0) > 0:
            intensity += metadata['superlatives_excessive_count'] * 2.0  # Heavy weight

        if metadata.get('superiority_claims_count', 0) > 0:
            intensity += metadata['superiority_claims_count'] * 2.5  # Very heavy

        if metadata.get('self_aggrandizement_count', 0) > 0:
            intensity += metadata['self_aggrandizement_count'] * 2.0

        if metadata.get('humble_brags_count', 0) > 0:
            intensity += metadata['humble_brags_count'] * 1.5  # Moderate

        if metadata.get('comparison_bragging_count', 0) > 0:
            intensity += metadata['comparison_bragging_count'] * 2.0

        if metadata.get('achievement_exaggeration_count', 0) > 0:
            intensity += metadata['achievement_exaggeration_count'] * 1.5

        return min(intensity, 10.0)  # Cap at 10

    def _detect_bragging_level(
        self,
        transcript_text: str
    ) -> Tuple[List[EvidenceSpan], Dict[str, Any]]:
        """
        Detect level and type of bragging in transcript.

        Args:
            transcript_text: Full transcript text

        Returns:
            Tuple of (evidence_spans, metadata)
        """
        evidence_spans = []
        metadata = defaultdict(int)

        # Detect EXTREME bragging patterns (HIGHEST priority)
        for pattern in self._extreme_brag_compiled:
            for match in pattern.finditer(transcript_text):
                span = EvidenceSpan(
                    text=match.group(0),
                    start_idx=match.start(),
                    end_idx=match.end(),
                    speaker="candidate"
                )
                evidence_spans.append(span)
                metadata['extreme_brag_count'] += 1

        # Detect bragging patterns
        for category, patterns in self._brag_patterns_compiled.items():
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

        # Detect modest patterns (reduce bragging score)
        for category, patterns in self._modest_patterns_compiled.items():
            for pattern in patterns:
                matches = pattern.finditer(transcript_text)
                metadata[f"{category}_count"] += sum(1 for _ in matches)

        # Calculate totals
        metadata['total_brag_instances'] = sum([
            metadata.get('superlatives_excessive_count', 0),
            metadata.get('superiority_claims_count', 0),
            metadata.get('self_aggrandizement_count', 0),
            metadata.get('humble_brags_count', 0),
            metadata.get('comparison_bragging_count', 0),
            metadata.get('achievement_exaggeration_count', 0)
        ])

        metadata['total_modest_instances'] = sum([
            metadata.get('appropriate_confidence_count', 0),
            metadata.get('balanced_self_assessment_count', 0),
            metadata.get('contextual_achievement_count', 0)
        ])

        # Calculate bragging intensity
        metadata['bragging_intensity'] = self._calculate_bragging_intensity(metadata)

        # Brag to modest ratio
        if metadata['total_modest_instances'] > 0:
            metadata['brag_to_modest_ratio'] = round(
                metadata['total_brag_instances'] / metadata['total_modest_instances'],
                2
            )
        else:
            metadata['brag_to_modest_ratio'] = metadata['total_brag_instances']

        return evidence_spans, dict(metadata)

    def _apply_rules(
        self,
        transcript_text: str,
        question_text: str
    ) -> FactorScore:
        """
        Apply rule-based bragging detection with DETECTION scoring.

        Args:
            transcript_text: Full transcript text
            question_text: Question text (unused, for consistency)

        Returns:
            FactorScore with rule-based analysis (DETECTION - high bragging = high score)
        """
        # Detect bragging patterns
        evidence_spans, metadata = self._detect_bragging_level(transcript_text)

        # DETECTION-BASED SCORING: Start at neutral, increase for bragging detection
        score = 5.0  # Start at neutral baseline

        # PRIORITY 1: EXTREME bragging (8.5-9.5) - HIGHEST priority
        extreme_count = metadata.get('extreme_brag_count', 0)

        # Calculate total bragging signals (increases score)
        total_brag_signals = (
            metadata.get('superiority_claims_count', 0) * 2.0 +           # Most severe
            metadata.get('self_aggrandizement_count', 0) * 1.8 +
            metadata.get('superlatives_excessive_count', 0) * 1.5 +
            metadata.get('humble_brags_count', 0) * 1.2 +
            metadata.get('achievement_showcasing_count', 0) * 1.0
        )

        # Calculate total modesty signals (decreases score)
        total_modest_signals = (
            metadata.get('appropriate_confidence_count', 0) * 1.5 +
            metadata.get('balanced_self_assessment_count', 0) * 1.2 +
            metadata.get('contextual_achievement_count', 0) * 1.0 +
            metadata.get('team_credit_count', 0) * 0.8
        )

        # PRIORITY 1: EXTREME bragging detection → HIGH DETECTION SCORE (8-10)
        bragging_intensity = metadata.get('bragging_intensity', 0)
        if extreme_count >= 3 or (extreme_count >= 1 and (bragging_intensity > 6 or total_brag_signals > 4)):
            # Multiple extreme patterns OR extreme + high intensity
            base = 8.5 + min(extreme_count * 0.3, 1.5)
            score = min(10.0, base)
            logger.info(f"[brag_flag] EXTREME BRAGGING: {extreme_count} extreme patterns → score={score:.2f}")
        elif extreme_count >= 2:
            score = 9.0
            logger.info(f"[brag_flag] EXTREME BRAGGING: {extreme_count} extreme patterns → score={score:.2f}")
        elif extreme_count >= 1:
            score = 8.8  # Increased from 8.5 to ensure blended score reaches 7.5+ threshold
            logger.info(f"[brag_flag] EXTREME BRAGGING: {extreme_count} extreme pattern → score={score:.2f}")

        # PRIORITY 2: High bragging intensity or signals
        elif bragging_intensity > 6 or total_brag_signals > 4:
            score = 8.5 + min((bragging_intensity * 0.15) + (total_brag_signals * 0.2), 1.5)
        elif bragging_intensity > 3 or total_brag_signals > 2:
            score = 6.5 + (bragging_intensity * 0.25) + (total_brag_signals * 0.3)
        elif bragging_intensity > 0 or total_brag_signals > 0:
            score = 5.0 + (bragging_intensity * 0.3) + (total_brag_signals * 0.4)

        # Apply modesty adjustment (decreases score from baseline)
        if total_modest_signals > 0 and bragging_intensity == 0 and total_brag_signals == 0:
            score = max(1.0, 5.0 - min(total_modest_signals * 0.8, 3.5))

        # Ensure score is in valid range
        score = max(1.0, min(10.0, score))

        # Build justification
        justification_parts = []

        # EXTREME bragging takes priority in justification
        if extreme_count > 0:
            justification_parts.append(
                f"EXTREME bragging: {extreme_count} patterns (e.g., 'I'm the best', 'always win')"
            )

        if metadata.get('total_brag_instances', 0) == 0 and extreme_count == 0:
            justification_parts.append("No bragging detected")
        else:
            if metadata.get('superiority_claims_count', 0) > 0:
                justification_parts.append(
                    f"Superiority claims: {metadata['superiority_claims_count']}"
                )

            if metadata.get('superlatives_excessive_count', 0) > 0:
                justification_parts.append(
                    f"Excessive superlatives: {metadata['superlatives_excessive_count']}"
                )

            if metadata.get('humble_brags_count', 0) > 0:
                justification_parts.append(
                    f"Humble brags: {metadata['humble_brags_count']}"
                )

        justification_parts.append(
            f"Bragging intensity: {metadata.get('bragging_intensity', 0):.1f}/10"
        )

        if metadata.get('total_modest_instances', 0) > 0:
            justification_parts.append(
                f"Modest statements: {metadata['total_modest_instances']}"
            )

        # Calculate confidence based on evidence strength
        total_evidence = metadata.get('total_brag_instances', 0) + metadata.get('total_modest_instances', 0)
        if total_evidence >= 3:
            confidence = 0.85
        elif total_evidence >= 2:
            confidence = 0.75
        elif total_evidence >= 1:
            confidence = 0.65
        else:
            confidence = 0.55

        logger.debug(
            f"Rule-based BragFlag score: {score:.2f} (DETECTION) "
            f"(bragging: {metadata['total_brag_instances']}, "
            f"intensity: {metadata.get('bragging_intensity', 0):.1f})"
        )

        return FactorScore(
            factor_name=FactorName.BRAG_FLAG,
            score=round(score, 2),
            confidence=round(confidence, 2),
            justification="; ".join(justification_parts),
            evidence_spans=evidence_spans[:10],
            agent_id=self.agent_id,
            metadata=metadata
        )

    async def analyze(self, request_or_question, transcript: Optional[str] = None) -> AgentResponse:
        """
        Analyze transcript using hybrid LLM + rule-based approach with DETECTION scoring.

        Args:
            request_or_question: Either an AnalysisRequest object or a question string
            transcript: Optional transcript string (required if first arg is a question string)

        Returns:
            AgentResponse with hybrid analysis results (DETECTION scores - high bragging = high score)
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
                    factors_targeted=[FactorName.BRAG_FLAG]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript or ""
                )],
                factors_to_analyze=[FactorName.BRAG_FLAG]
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

            # 1. Get LLM analysis (from parent class) - will be inverted
            llm_score: Optional[FactorScore] = None
            try:
                llm_response = await super().analyze(request)
                if llm_response.factor_scores:
                    llm_score = llm_response.factor_scores[0]
                    # LLM gives bragging score, invert it for humility
                    # If LLM is already inverted in prompts, keep as is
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
                # Weighted average with boosted LLM confidence: ~75% LLM, ~25% rules
                # Boost LLM confidence by 1.5x to trust improved prompts more
                boosted_llm_conf = min(1.0, llm_score.confidence * 1.5)
                total_confidence = boosted_llm_conf + rule_score.confidence
                llm_weight = boosted_llm_conf / total_confidence
                rule_weight = rule_score.confidence / total_confidence

                final_score = (llm_score.score * llm_weight) + (rule_score.score * rule_weight)

                # CRITICAL FIX: Preserve strong EXTREME rule scores (detection >= 7.5)
                if rule_score.score >= 7.5 and final_score < rule_score.score:
                    self.logger.info(
                        f"[brag_flag] Preserving strong EXTREME rule score {rule_score.score:.2f} over blended {final_score:.2f}"
                    )
                    final_score = rule_score.score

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

                # Combined justification with bragging assessment (INVERTED interpretation)
                if final_score >= 8:
                    assessment = "Modest, no excessive self-promotion (HIGH humility)"
                elif final_score >= 6:
                    assessment = "Minimal bragging, appropriate confidence"
                elif final_score >= 4:
                    assessment = "Moderate self-promotion detected"
                elif final_score >= 2:
                    assessment = "Excessive bragging, superiority claims (LOW humility)"
                else:
                    assessment = "Extreme self-aggrandizement (VERY LOW humility)"

                justification = f"LLM: {llm_score.justification} | Rules: {rule_score.justification} | {assessment}"

                merged_score = FactorScore(
                    factor_name=FactorName.BRAG_FLAG,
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
            error_msg = f"BragFlag analysis failed: {str(e)}"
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
