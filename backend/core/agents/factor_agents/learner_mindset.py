"""
LearnerMindset Factor Agent.

This agent evaluates the candidate's eagerness to learn, grow, and continuously
improve. It distinguishes between genuine learning orientation and superficial
claims, assessing growth mindset versus fixed mindset indicators.

Scoring Rubric:
- 8-10: Strong growth mindset with concrete learning examples and future intentions
- 6-7:  Demonstrates learning orientation with some specific examples
- 4-5:  Mixed - mentions learning but lacks concrete examples or depth
- 2-3:  Limited learning focus, mostly task-focused rather than growth-focused
- 0-1:  Fixed mindset indicators, resistance to learning, know-it-all attitude

The agent combines LLM-based analysis with rule-based pattern matching
to detect genuine learning orientation and growth mindset.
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


class LearnerMindsetAgent(LLMAgent):
    """
    Agent for evaluating learning orientation and growth mindset.

    This agent assesses how candidates approach learning, skill development,
    and continuous improvement in their professional context.
    """

    # Growth mindset patterns (positive indicators)
    GROWTH_PATTERNS = {
        'learning_eagerness': [
            r'\b(?:eager|excited|motivated|passionate) (?:to|about) (?:learn(?:ing)?|grow(?:ing)?|develop(?:ing)?)\b',
            r'\b(?:love[ds]?|enjoy(?:ed)?|embrace[ds]?) (?:learning|growing|developing)\b',
            r'\b(?:opportunity|chance) (?:to|for) (?:learn|grow|develop|improve)\b',
            r'\b(?:continuous|ongoing|constant|always) (?:learning|improvement|development|growth)\b',
        ],
        'learning_actions': [
            r'\b(?:took|enrolled|attended|completed|pursued) (?:a )?(?:course|training|workshop|certification|class)\b',
            r'\b(?:learned|studied|practiced|mastered|acquired) (?:new )?(?:skill|knowledge|technique|technology)\b',
            r'\b(?:read|researched|explored|investigated|studied) (?:about|on|into)\b',
            r'\b(?:sought|asked for|requested|obtained) (?:feedback|guidance|mentorship|advice)\b',
        ],
        'curiosity_indicators': [
            r'\b(?:wanted|needed|curious) (?:to )?(?:understand|know|learn|figure out)\b',
            r'\b(?:asked|posed) (?:questions|why|how)\b',
            r'\b(?:explored|experimented|tried|tested) (?:different|new|various)\b',
            r'\b(?:deep dive|dug (?:deeper|into)|investigated further)\b',
        ],
        'skill_development': [
            r'\b(?:developed|built|honed|improved|enhanced) (?:my )?(?:skills?|abilities|capabilities|expertise)\b',
            r'\b(?:new|additional|more) (?:skills?|knowledge|competenc(?:y|ies))\b',
            r'\b(?:upskill(?:ing|ed)?|reskill(?:ing|ed)?|cross-skill(?:ing|ed)?)\b',
            r'\b(?:self-(?:taught|trained|educated|learning)|autodidact)\b',
        ],
        'future_learning': [
            r'\b(?:plan(?:ning)? to|want to|would like to|hope to|aim to) (?:learn|study|master|develop)\b',
            r'\b(?:next step|future goal|learning path) (?:is|includes|involves) (?:to )?(?:learn|study)\b',
            r'\b(?:looking forward to|excited about) (?:learning|developing|growing)\b',
        ]
    }

    # Fixed mindset patterns (negative indicators)
    FIXED_PATTERNS = {
        'resistance_to_learning': [
            r'\b(?:already (?:know|knew)|nothing (?:new )?to learn|don\'?t need to learn)\b',
            r'\b(?:waste (?:of )?time|unnecessary|pointless) (?:to )?(?:learn|study|train)\b',
            r'\b(?:too (?:old|experienced|senior)|beyond) (?:to|for) (?:learn(?:ing)?)\b',
            r'\b(?:not (?:interested|willing|open) (?:in|to) (?:learning|new))\b',
        ],
        'know_it_all': [
            r'\b(?:I )?(?:already (?:know|understand)|familiar with) (?:everything|all|most)\b',
            r'\b(?:expert|master) (?:already|at everything)\b',
            r'\b(?:no need|don\'?t need) (?:to|for) (?:training|learning|education)\b',
        ],
        'fixed_ability_beliefs': [
            r'\b(?:not (?:good|talented|smart) (?:at|enough)|can\'?t (?:learn|do|understand))\b',
            r'\b(?:born with|natural talent|innate ability) (?:or nothing|only)\b',
            r'\b(?:some people (?:can|are)|others (?:can\'?t|aren\'?t))\b',
        ]
    }

    # Learning outcome patterns
    OUTCOME_PATTERNS = {
        'skill_acquisition': [
            r'\b(?:learned|acquired|gained|developed|mastered|picked up) (?:how to|the ability to)\b',
            r'\b(?:became|got) (?:better|proficient|skilled|competent) (?:at|in|with)\b',
            r'\b(?:now (?:I )?(?:can|know|understand)|able to)\b',
        ],
        'knowledge_application': [
            r'\b(?:applied|used|implemented|leveraged) (?:what I learned|new (?:knowledge|skills?))\b',
            r'\b(?:put (?:into )?practice|utilized|deployed) (?:my )?(?:learning|new skills?)\b',
        ]
    }

    def __init__(self):
        """Initialize LearnerMindset agent with factor-specific configuration."""
        super().__init__(
            agent_id="learner_mindset_agent",
            factors=[FactorName.LEARNER_MINDSET],
            config={
                "model": "gpt-5-mini",  # FIXED: OpenAI format, not OpenRouter
                "temperature": 1.0,  # gpt-5-mini only supports 1.0
                "max_tokens": 5000  # INCREASED for reasoning model
            }
        )

        # Compile regex patterns for efficiency
        self._growth_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.GROWTH_PATTERNS.items()
        }

        self._fixed_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.FIXED_PATTERNS.items()
        }

        self._outcome_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.OUTCOME_PATTERNS.items()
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

    def _extract_skills_mentioned(self, text: str) -> List[str]:
        """
        Extract specific skills or knowledge areas mentioned.

        Args:
            text: Transcript text

        Returns:
            List of identified skills/knowledge areas
        """
        skills = []

        # Common skill patterns
        skill_patterns = [
            r'\b(?:learned|studying|mastering|developing) ([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b',  # Capitalized terms
            r'\b(?:Python|Java|JavaScript|React|SQL|AWS|Docker|Kubernetes|machine learning|data science|agile)\b',  # Tech skills
            r'\b(?:leadership|communication|project management|time management|problem solving)\b',  # Soft skills
        ]

        for pattern in skill_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                skill = match.group(1) if match.lastindex else match.group(0)
                if skill and len(skill) > 2:
                    skills.append(skill.strip())

        # Return unique skills
        return list(set(skills))[:10]  # Limit to 10 unique skills

    def _detect_learning_orientation(
        self,
        transcript_text: str
    ) -> Tuple[float, List[EvidenceSpan], Dict[str, Any]]:
        """
        Detect learning orientation and growth mindset indicators.

        Args:
            transcript_text: Full transcript text

        Returns:
            Tuple of (score, evidence_spans, metadata)
        """
        evidence_spans = []
        metadata = defaultdict(int)

        # Detect growth mindset patterns (positive)
        for category, patterns in self._growth_patterns_compiled.items():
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

        # Detect fixed mindset patterns (negative)
        for category, patterns in self._fixed_patterns_compiled.items():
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

        # Detect learning outcomes
        for category, patterns in self._outcome_patterns_compiled.items():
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

        # Extract specific skills mentioned
        skills_mentioned = self._extract_skills_mentioned(transcript_text)
        metadata['skills_mentioned'] = skills_mentioned
        metadata['skills_count'] = len(skills_mentioned)

        return evidence_spans, dict(metadata)

    def _apply_rules(
        self,
        transcript_text: str,
        question_text: str
    ) -> FactorScore:
        """
        AGGRESSIVE rule-based learning orientation detection.

        Returns extreme scores (1-3 or 7-10) when patterns are detected.
        Only returns 5.0 if truly no patterns found.

        Args:
            transcript_text: Full transcript text
            question_text: Question text (unused, for consistency)

        Returns:
            FactorScore with rule-based analysis
        """
        # Detect learning patterns
        evidence_spans, metadata = self._detect_learning_orientation(transcript_text)

        # Calculate total indicators for aggressive scoring
        total_growth = sum([
            metadata.get('learning_actions_count', 0),
            metadata.get('learning_eagerness_count', 0),
            metadata.get('curiosity_indicators_count', 0),
            metadata.get('skill_development_count', 0),
            metadata.get('future_learning_count', 0),
            metadata.get('skill_acquisition_count', 0),
            metadata.get('knowledge_application_count', 0)
        ])

        total_fixed = sum([
            metadata.get('resistance_to_learning_count', 0),
            metadata.get('know_it_all_count', 0),
            metadata.get('fixed_ability_beliefs_count', 0)
        ])

        skills_count = metadata.get('skills_count', 0)
        learning_actions = metadata.get('learning_actions_count', 0)

        # DIFFERENTIATED SCORING LOGIC - Fixed to properly detect absence
        score = 5.0
        confidence = 0.50  # Default low confidence for neutral

        # FIXED MINDSET DETECTION FIRST (prevents being overridden)
        # TERRIBLE fixed mindset (1.5-2.5) - Strong resistance
        if total_fixed >= 3:
            score = 1.5
            confidence = 0.90
            justification = f"Terrible: {total_fixed} fixed mindset indicators, {total_growth} growth signals"

        # POOR fixed mindset (2.5-3.5) - Clear resistance
        elif total_fixed >= 2:
            score = 2.5
            confidence = 0.85
            justification = f"Poor: {total_fixed} fixed mindset indicators, {total_growth} growth signals"

        # SOME FIXED MINDSET (3.5-4.5)
        elif total_fixed >= 1:
            score = 3.5
            confidence = 0.75
            justification = f"Below average: {total_fixed} fixed mindset indicator(s)"

        # OUTSTANDING learning mindset (9.0-10.0) - Multiple concrete actions
        elif learning_actions >= 3 or (total_growth >= 5 and skills_count >= 2):
            score = 9.5
            confidence = 0.95
            justification = f"Outstanding: {learning_actions} learning actions, {total_growth} indicators, {skills_count} skills"

        # EXCEPTIONAL learning mindset (8.5-9.0) - Clear concrete examples
        elif learning_actions >= 2 or (total_growth >= 4 and skills_count >= 2):
            score = 9.0
            confidence = 0.90
            justification = f"Exceptional: {learning_actions} learning actions, {total_growth} indicators"

        # STRONG learning mindset (8.0-8.5) - Good evidence
        elif learning_actions >= 1 or (total_growth >= 3 and skills_count >= 1):
            score = 8.3
            confidence = 0.85
            justification = f"Excellent: {learning_actions} learning action(s), {total_growth} indicators"

        # GOOD learning signals (7.0-8.0) - Multiple indicators
        elif total_growth >= 3 or skills_count >= 2:
            score = 7.5
            confidence = 0.80
            justification = f"Good: {total_growth} learning indicators, {skills_count} skills"

        # MODERATE learning signals (6.0-7.0) - Some indicators
        elif total_growth >= 2:
            score = 6.5
            confidence = 0.70
            justification = f"Above average: {total_growth} learning indicators"

        # WEAK learning signals (5.0-6.0) - Minimal mention
        elif total_growth >= 1:
            score = 5.5
            confidence = 0.60
            justification = f"Average: {total_growth} learning indicator (minimal)"

        # TRUE NEUTRAL - no patterns detected at all
        else:
            score = 4.5
            confidence = 0.50
            justification = "Below average: No learning discussion or mindset indicators"

        # Store metadata
        metadata['total_growth_indicators'] = total_growth
        metadata['total_fixed_indicators'] = total_fixed
        metadata['growth_to_fixed_ratio'] = round(
            total_growth / total_fixed, 2
        ) if total_fixed > 0 else total_growth

        logger.debug(
            f"AGGRESSIVE Rule-based LearnerMindset: score={score:.2f}, conf={confidence:.2f} "
            f"(growth: {total_growth}, fixed: {total_fixed})"
        )

        return FactorScore(
            factor_name=FactorName.LEARNER_MINDSET,
            score=round(score, 2),
            confidence=round(confidence, 2),
            justification=justification,
            evidence_spans=evidence_spans[:10],
            agent_id=self.agent_id,
            metadata=metadata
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
                    factors_targeted=[FactorName.LEARNER_MINDSET]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript_text
                )],
                factors_to_analyze=[FactorName.LEARNER_MINDSET]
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
                # Weighted average: 75% LLM, 25% rules (trust LLM more for nuanced learning assessment)
                llm_weight = 0.75
                rule_weight = 0.25

                final_score = (llm_score.score * llm_weight) + (rule_score.score * rule_weight)

                # Preserve strong rule scores when they're higher
                if rule_score.score >= 7.5 and final_score < rule_score.score:
                    self.logger.debug(
                        "[learner_mindset] Preserving strong rule score %.2f over blended %.2f",
                        rule_score.score,
                        final_score,
                    )
                    final_score = rule_score.score

                # CRITICAL FIX: Also preserve strong LLM scores when rules pull them down
                elif llm_score.score >= 8.5 and final_score < llm_score.score - 0.5:
                    self.logger.debug(
                        "[learner_mindset] Preserving excellent LLM score %.2f over blended %.2f (rule=%.2f)",
                        llm_score.score,
                        final_score,
                        rule_score.score
                    )
                    final_score = max(final_score, llm_score.score - 0.3)  # Allow small pull-down

                # Adjust confidence based on agreement
                score_diff = abs(llm_score.score - rule_score.score)
                if score_diff <= 1.0:
                    final_confidence = min(llm_score.confidence + 0.1, 1.0)
                elif score_diff <= 2.0:
                    final_confidence = llm_score.confidence
                else:
                    final_confidence = max(llm_score.confidence - 0.15, 0.5)

                if rule_score.score >= 7.5:
                    final_confidence = max(final_confidence, rule_score.confidence)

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

                # Combined justification with growth assessment
                if final_score >= 7:
                    assessment = "Strong growth mindset demonstrated"
                elif final_score >= 5:
                    assessment = "Moderate learning orientation"
                elif final_score >= 3:
                    assessment = "Limited learning focus"
                else:
                    assessment = "Fixed mindset or resistance to learning"

                justification = f"LLM: {llm_score.justification} | Rules: {rule_score.justification} | {assessment}"

                merged_score = FactorScore(
                    factor_name=FactorName.LEARNER_MINDSET,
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
            error_msg = f"LearnerMindset analysis failed: {str(e)}"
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
