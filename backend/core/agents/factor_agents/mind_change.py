"""
MindChange factor-specific agent.

This agent scores the "Mind Change" humility factor, which measures
a candidate's openness to new perspectives, willingness to change opinions,
and intellectual flexibility.

Uses hybrid approach: LLM analysis + rule-based pattern matching +
thought evolution tracking across the conversation.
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
    EvidenceSpan,
    TranscriptSegment
)


class MindChangeAgent(LLMAgent):
    """
    Agent specialized in scoring the MindChange humility factor.

    This agent uses a sophisticated hybrid approach:
    1. LLM-based semantic analysis for nuanced understanding
    2. Rule-based pattern matching for explicit openness/rigidity signals
    3. Thought evolution tracking to detect actual position changes
    4. Weighted merging of all three analyses

    Patterns detected:
    - Openness: Receptivity to new ideas and perspectives
    - Rigidity: Inflexibility and closed-mindedness
    - Evolution: Actual changes in position or viewpoint
    """

    # Openness patterns (positive signals for receptivity)
    OPENNESS_PATTERNS = [
        r"\bgood\s+point\b",
        r"\bi\s+see\s+what\s+you\s+mean\b",
        r"\bthat's\s+interesting\b",
        r"\bi\s+hadn't\s+thought\s+(of|about)\s+that\b",
        r"\bwilling\s+to\s+consider\b",
        r"\bopen\s+to\s+(new\s+)?(ideas|perspectives|suggestions)\b",
        r"\btell\s+me\s+more\b",
        r"\bi'm\s+listening\b",
        r"\bhelp\s+me\s+understand\b",
        r"\bmaybe\s+you're\s+right\b",
        r"\byou\s+have\s+a\s+point\b",
        r"\bi\s+can\s+see\s+(that|where)\b",
        r"\bthat\s+makes\s+sense\b",
        r"\bi\s+appreciate\s+(that|your)\s+(perspective|input|view)\b",
        r"\bvalid\s+(point|concern|perspective)\b",
        r"\bi\s+understand\s+your\s+(perspective|view|point)\b",
        r"\bopen-minded\b",
        r"\bflexible\s+(in|about|on)\b",
        r"\bwilling\s+to\s+learn\b",
        r"\blet\s+me\s+think\s+about\s+that\b",
        r"\bi\s+should\s+reconsider\b",
    ]

    # Rigidity patterns (negative signals for inflexibility)
    RIGIDITY_PATTERNS = [
        r"\bnever\s+change\s+(my\s+)?(mind|opinion)\b",
        r"\balways\s+been\s+(this\s+)?way\b",
        r"\bobviously\b",
        r"\bclearly\s+(wrong|incorrect|mistaken)\b",
        r"\bno\s+way\s+(i'm|i\s+am|that)\b",
        r"\babsolutely\s+not\b",
        r"\bi\s+refuse\s+to\b",
        r"\bstick\s+(to|with)\s+my\b",
        r"\bwon't\s+budge\b",
        r"\bstand\s+my\s+ground\b",
        r"\bnon-negotiable\b",
        r"\bcase\s+closed\b",
        r"\bend\s+of\s+(story|discussion)\b",
        r"\bperiod\.\s*$",
        r"\bthat's\s+final\b",
        r"\bno\s+question\s+about\s+it\b",
        r"\bwithout\s+(a\s+)?doubt\b",
        r"\bi\s+know\s+i'm\s+right\b",
        r"\bmy\s+way\s+or\b",
        r"\bcompletely\s+(certain|sure)\b",
    ]

    # Evolution patterns (strong positive signals for actual change)
    EVOLUTION_PATTERNS = [
        r"\binitially\s+i\s+thought\b.*\bbut\s+(now|later)\b",
        r"\bat\s+first\s+i\s+(thought|believed)\b.*\b(now|however|but)\b",
        r"\bi\s+used\s+to\s+(think|believe)\b.*\b(but|now|however)\b",
        r"\bchanged\s+my\s+(mind|opinion|view|perspective)\b",
        r"\brevised\s+my\s+(thinking|view|opinion)\b",
        r"\bi've\s+come\s+to\s+(realize|see|understand)\b",
        r"\bin\s+retrospect\b",
        r"\blooking\s+back\b.*\b(should\s+have|would\s+have|realize)\b",
        r"\bnew\s+perspective\b",
        r"\bshifted\s+my\s+(thinking|view|position)\b",
        r"\bevolve(d)?\s+my\s+(thinking|understanding)\b",
        r"\bi\s+was\s+wrong\s+about\b",
        r"\bi\s+stand\s+corrected\b",
        r"\byou\s+changed\s+my\s+mind\b",
        r"\bi\s+see\s+it\s+differently\s+now\b",
        r"\bupdated\s+my\s+(view|understanding)\b",
        r"\bno\s+longer\s+(think|believe)\b",
        r"\bused\s+to\s+be\s+convinced\b.*\b(but|now|however)\b",
    ]

    # Temporal markers for early/late position tracking
    EARLY_MARKERS = [
        r"\bat\s+(the\s+)?(start|beginning|first)\b",
        r"\binitially\b",
        r"\boriginally\b",
        r"\bmy\s+first\s+(thought|instinct|reaction)\b",
    ]

    LATE_MARKERS = [
        r"\bnow\b",
        r"\bcurrently\b",
        r"\bat\s+this\s+point\b",
        r"\bafter\s+(thinking|considering|hearing)\b",
        r"\bin\s+the\s+end\b",
        r"\bultimately\b",
    ]

    def __init__(
        self,
        agent_id: str = "mind_change_agent",
        llm_client: Optional[LLMClient] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the MindChange agent.

        Args:
            agent_id: Unique identifier for this agent
            llm_client: Optional LLM client (creates default if None)
            config: Optional configuration dictionary
        """
        # Set default config
        default_config = {
            "llm_weight": 0.5,  # Weight for LLM score
            "rule_weight": 0.3,  # Weight for rule-based score
            "evolution_weight": 0.2,  # Weight for evolution detection
            "openness_boost": 2.0,  # Points per openness pattern
            "evolution_boost": 3.0,  # Points per evolution pattern
            "rigidity_penalty": 1.5,  # Points per rigidity pattern
            "min_confidence": 0.3,
            "model": "gpt-5-mini",  # FIXED: OpenAI format, not OpenRouter
            "temperature": 1.0,  # gpt-5-mini only supports 1.0
            "max_tokens": 5000,  # INCREASED for reasoning model
        }

        # Merge with provided config
        merged_config = {**default_config, **(config or {})}

        # Initialize parent with MindChange factor
        super().__init__(
            agent_id=agent_id,
            factors=[FactorName.MIND_CHANGE],
            llm_client=llm_client,
            config=merged_config
        )

        # factor_prompts is already populated by parent's _load_prompts()
        # No need to reassign it here

        self.logger.info(
            f"Initialized MindChange agent with "
            f"llm_weight={merged_config['llm_weight']}, "
            f"rule_weight={merged_config['rule_weight']}, "
            f"evolution_weight={merged_config['evolution_weight']}"
        )

    async def analyze(self, request_or_question, transcript: Optional[str] = None) -> AgentResponse:
        """
        Analyze transcript using hybrid LLM + rules + evolution tracking.

        Process:
        1. Run LLM analysis (from parent class)
        2. Run rule-based pattern matching
        3. Detect thought evolution across conversation
        4. Merge all three analyses with weighted average
        5. Return combined AgentResponse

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
            request = AnalysisRequest(
                session_id="test_session",
                question=InterviewQuestion(
                    question_id="q1",
                    question_text=request_or_question,
                    factors_targeted=[FactorName.MIND_CHANGE]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript or ""
                )],
                factors_to_analyze=[FactorName.MIND_CHANGE]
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
                self.logger.warning(f"LLM analysis failed, using rules + evolution: {e}")

            # 2. Get rule-based analysis
            rule_score = self._apply_mind_change_rules(
                transcript_text=transcript_text,
                question_text=request.question.question_text
            )
            self.logger.info(
                f"Rule-based analysis: score={rule_score.score:.2f}, "
                f"confidence={rule_score.confidence:.2f}"
            )

            # 3. Detect thought evolution
            evolution_score = self._detect_thought_evolution(
                transcript_segments=request.transcript,
                transcript_text=transcript_text
            )
            self.logger.info(
                f"Evolution analysis: score={evolution_score.score:.2f}, "
                f"confidence={evolution_score.confidence:.2f}"
            )

            # 4. Merge all analyses
            if llm_score:
                final_score = self._merge_analyses(
                    llm_score=llm_score,
                    rule_score=rule_score,
                    evolution_score=evolution_score,
                    transcript_text=transcript_text
                )
            else:
                # Merge rules + evolution if LLM failed
                final_score = self._merge_rule_evolution(
                    rule_score=rule_score,
                    evolution_score=evolution_score,
                    transcript_text=transcript_text
                )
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

    def _apply_mind_change_rules(
        self,
        transcript_text: str,
        question_text: str
    ) -> FactorScore:
        """
        Apply rule-based pattern matching to score openness and flexibility.

        Scoring logic:
        - Start at 5.0 (neutral)
        - +2.0 per openness pattern (max +4.0)
        - +3.0 per evolution pattern (max +4.0)
        - -1.5 per rigidity pattern (max -4.0)
        - Clamp to 0-10 range

        Args:
            transcript_text: Full transcript as string
            question_text: The interview question

        Returns:
            FactorScore based on rule matching
        """
        # Find all pattern matches
        openness_matches = self._find_patterns(
            transcript_text,
            self.OPENNESS_PATTERNS,
            "openness"
        )

        rigidity_matches = self._find_patterns(
            transcript_text,
            self.RIGIDITY_PATTERNS,
            "rigidity"
        )

        evolution_matches = self._find_patterns(
            transcript_text,
            self.EVOLUTION_PATTERNS,
            "evolution"
        )

        # Count matches
        openness_count = len(openness_matches)
        rigidity_count = len(rigidity_matches)
        evolution_count = len(evolution_matches)

        self.logger.debug(
            f"Pattern matches - openness: {openness_count}, "
            f"evolution: {evolution_count}, "
            f"rigidity: {rigidity_count}"
        )

        # Calculate score
        base_score = 5.0

        # Get weights from config
        openness_boost_per = self.config.get("openness_boost", 2.0)
        evolution_boost_per = self.config.get("evolution_boost", 3.0)
        rigidity_penalty_per = self.config.get("rigidity_penalty", 1.5)

        # Calculate boosts/penalties
        openness_boost = min(4.0, openness_count * openness_boost_per)
        evolution_boost = min(4.0, evolution_count * evolution_boost_per)
        rigidity_penalty = min(4.0, rigidity_count * rigidity_penalty_per)

        # Final score
        raw_score = base_score + openness_boost + evolution_boost - rigidity_penalty
        score = max(0.0, min(10.0, raw_score))

        # Calculate confidence based on evidence strength
        total_matches = openness_count + evolution_count + rigidity_count
        if total_matches == 0:
            confidence = 0.3  # Low confidence with no matches
        elif total_matches >= 5:
            confidence = 0.9  # High confidence with many matches
        else:
            confidence = 0.5 + (total_matches * 0.08)

        # Generate justification
        justification = self._generate_rule_justification(
            openness_count=openness_count,
            evolution_count=evolution_count,
            rigidity_count=rigidity_count,
            score=score
        )

        # Collect all evidence spans
        all_matches = openness_matches + evolution_matches + rigidity_matches

        # Extract evidence spans
        evidence_texts = [match[0] for match in all_matches[:10]]
        evidence_spans = self._extract_evidence_spans(
            transcript_text=transcript_text,
            evidence_texts=evidence_texts,
            max_spans=10,
            fuzzy_match=True
        )

        return FactorScore(
            factor_name=FactorName.MIND_CHANGE,
            score=score,
            confidence=confidence,
            justification=justification,
            evidence_spans=evidence_spans,
            agent_id=self.agent_id,
            metadata={
                "analysis_type": "rule_based",
                "openness_count": openness_count,
                "evolution_count": evolution_count,
                "rigidity_count": rigidity_count,
                "total_pattern_matches": total_matches,
                "openness_boost": openness_boost,
                "evolution_boost": evolution_boost,
                "rigidity_penalty": rigidity_penalty,
            }
        )

    def _detect_thought_evolution(
        self,
        transcript_segments: List[TranscriptSegment],
        transcript_text: str
    ) -> FactorScore:
        """
        Detect actual thought evolution by tracking position changes.

        This method:
        1. Divides transcript into early/late sections
        2. Looks for position changes between sections
        3. Detects temporal markers indicating evolution
        4. Scores based on genuine change vs consistency

        Args:
            transcript_segments: List of transcript segments
            transcript_text: Full transcript as string

        Returns:
            FactorScore based on evolution detection
        """
        # Split transcript into thirds for early/middle/late analysis
        total_segments = len(transcript_segments)
        if total_segments < 3:
            # Too short for evolution tracking
            return FactorScore(
                factor_name=FactorName.MIND_CHANGE,
                score=5.0,
                confidence=0.2,
                justification="Transcript too short for evolution tracking.",
                evidence_spans=[],
                agent_id=self.agent_id,
                metadata={"analysis_type": "evolution", "segments_too_few": True}
            )

        early_cutoff = total_segments // 3
        late_start = (total_segments * 2) // 3

        # Get early and late segments
        early_segments = transcript_segments[:early_cutoff]
        late_segments = transcript_segments[late_start:]

        early_text = self._build_transcript_text(early_segments, include_speaker=False)
        late_text = self._build_transcript_text(late_segments, include_speaker=False)

        # Look for evolution patterns
        evolution_matches = self._find_patterns(
            transcript_text,
            self.EVOLUTION_PATTERNS,
            "evolution"
        )

        # Look for temporal markers
        early_markers = self._find_patterns(transcript_text, self.EARLY_MARKERS, "early_marker")
        late_markers = self._find_patterns(transcript_text, self.LATE_MARKERS, "late_marker")

        # Count evolution indicators
        evolution_count = len(evolution_matches)
        temporal_pairs = min(len(early_markers), len(late_markers))

        # Check for contrasting language (simple heuristic)
        contrast_detected = self._detect_contrasting_positions(early_text, late_text)

        # Calculate score
        base_score = 5.0
        evolution_boost = min(4.0, evolution_count * 2.5)
        temporal_boost = min(2.0, temporal_pairs * 1.0)
        contrast_boost = 2.0 if contrast_detected else 0.0

        raw_score = base_score + evolution_boost + temporal_boost + contrast_boost
        score = max(0.0, min(10.0, raw_score))

        # Calculate confidence
        total_indicators = evolution_count + temporal_pairs + (1 if contrast_detected else 0)
        if total_indicators == 0:
            confidence = 0.3
        elif total_indicators >= 4:
            confidence = 0.95
        else:
            confidence = 0.5 + (total_indicators * 0.1)

        # Generate justification
        parts = []
        if evolution_count > 0:
            parts.append(f"{evolution_count} evolution statement(s)")
        if temporal_pairs > 0:
            parts.append(f"{temporal_pairs} temporal shift(s)")
        if contrast_detected:
            parts.append("contrasting positions detected")

        if parts:
            justification = f"Detected: {', '.join(parts)}. "
        else:
            justification = "No clear thought evolution detected. "

        if score >= 7.5:
            justification += "Strong openness to change."
        elif score >= 5.0:
            justification += "Moderate flexibility."
        else:
            justification += "Limited willingness to change."

        justification = justification[:200]

        # Extract evidence
        evidence_texts = [match[0] for match in evolution_matches[:10]]
        evidence_spans = self._extract_evidence_spans(
            transcript_text=transcript_text,
            evidence_texts=evidence_texts,
            max_spans=10,
            fuzzy_match=True
        )

        return FactorScore(
            factor_name=FactorName.MIND_CHANGE,
            score=score,
            confidence=confidence,
            justification=justification,
            evidence_spans=evidence_spans,
            agent_id=self.agent_id,
            metadata={
                "analysis_type": "evolution",
                "evolution_count": evolution_count,
                "temporal_pairs": temporal_pairs,
                "contrast_detected": contrast_detected,
                "total_indicators": total_indicators,
            }
        )

    def _detect_contrasting_positions(self, early_text: str, late_text: str) -> bool:
        """
        Detect if early and late positions appear to contrast.

        Uses simple heuristic: look for negation or contrasting keywords.

        Args:
            early_text: Text from early part of transcript
            late_text: Text from late part of transcript

        Returns:
            True if contrast detected, False otherwise
        """
        # Negation indicators
        negation_words = [
            "but", "however", "although", "though", "yet",
            "instead", "rather", "conversely", "on the contrary"
        ]

        # Check if late text contains negations
        late_lower = late_text.lower()
        has_negation = any(word in late_lower for word in negation_words)

        # Look for explicit contrast phrases
        contrast_phrases = [
            "changed my",
            "different from",
            "no longer",
            "used to think",
            "previously thought",
            "revised my",
        ]

        has_contrast = any(phrase in late_lower for phrase in contrast_phrases)

        return has_negation or has_contrast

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
                for match in re.finditer(pattern, text, re.IGNORECASE | re.DOTALL):
                    matched_text = match.group(0)
                    start_idx = match.start()
                    end_idx = match.end()
                    matches.append((matched_text, start_idx, end_idx))
                    self.logger.debug(
                        f"Found {pattern_type} pattern: '{matched_text[:50]}' at {start_idx}-{end_idx}"
                    )
            except re.error as e:
                self.logger.warning(f"Invalid regex pattern '{pattern}': {e}")

        return matches

    def _generate_rule_justification(
        self,
        openness_count: int,
        evolution_count: int,
        rigidity_count: int,
        score: float
    ) -> str:
        """
        Generate human-readable justification for rule-based score.

        Args:
            openness_count: Number of openness patterns found
            evolution_count: Number of evolution patterns found
            rigidity_count: Number of rigidity patterns found
            score: Final calculated score

        Returns:
            Justification string (max 200 chars)
        """
        parts = []

        if openness_count > 0:
            parts.append(f"{openness_count} openness signal(s)")
        if evolution_count > 0:
            parts.append(f"{evolution_count} evolution statement(s)")
        if rigidity_count > 0:
            parts.append(f"{rigidity_count} rigidity signal(s)")

        if not parts:
            justification = "No clear openness or rigidity patterns detected. "
        else:
            justification = f"Detected: {', '.join(parts)}. "

        if score >= 7.5:
            justification += "Strong intellectual flexibility."
        elif score >= 5.0:
            justification += "Moderate openness to change."
        else:
            justification += "Limited flexibility detected."

        return justification[:200]

    def _merge_analyses(
        self,
        llm_score: FactorScore,
        rule_score: FactorScore,
        evolution_score: FactorScore,
        transcript_text: str
    ) -> FactorScore:
        """
        Merge LLM, rule-based, and evolution analyses using DYNAMIC confidence-based weighting.

        Args:
            llm_score: Score from LLM analysis
            rule_score: Score from rule-based analysis
            evolution_score: Score from evolution detection
            transcript_text: Full transcript for validation

        Returns:
            Merged FactorScore
        """
        # Get base weights from config
        base_llm_weight = self.config.get("llm_weight", 0.5)
        base_rule_weight = self.config.get("rule_weight", 0.3)
        base_evolution_weight = self.config.get("evolution_weight", 0.2)

        # Calculate DYNAMIC weights based on confidence
        total_conf = llm_score.confidence + rule_score.confidence + evolution_score.confidence
        if total_conf > 0.1:
            conf_llm_weight = llm_score.confidence / total_conf
            conf_rule_weight = rule_score.confidence / total_conf
            conf_evo_weight = evolution_score.confidence / total_conf

            # Blend base and confidence weights (80% confidence-based, 20% base)
            llm_weight = 0.8 * conf_llm_weight + 0.2 * base_llm_weight
            rule_weight = 0.8 * conf_rule_weight + 0.2 * base_rule_weight
            evolution_weight = 0.8 * conf_evo_weight + 0.2 * base_evolution_weight
        else:
            llm_weight = base_llm_weight
            rule_weight = base_rule_weight
            evolution_weight = base_evolution_weight

        # Weighted average for score
        merged_score = (
            (llm_score.score * llm_weight) +
            (rule_score.score * rule_weight) +
            (evolution_score.score * evolution_weight)
        )

        strong_rule_signal = rule_score.score >= 7.5
        strong_evo_signal = evolution_score.score >= 7.5
        if (strong_rule_signal or strong_evo_signal) and merged_score < max(rule_score.score, evolution_score.score):
            dominant = max(rule_score.score, evolution_score.score)
            self.logger.debug(
                "MindChange strong signal %.2f preserved over blended score %.2f",
                dominant,
                merged_score,
            )
            merged_score = dominant

        # Weighted average for confidence
        merged_confidence = (
            (llm_score.confidence * llm_weight) +
            (rule_score.confidence * rule_weight) +
            (evolution_score.confidence * evolution_weight)
        )
        if strong_rule_signal or strong_evo_signal:
            merged_confidence = max(
                merged_confidence,
                rule_score.confidence if strong_rule_signal else 0.0,
                evolution_score.confidence if strong_evo_signal else 0.0,
            )

        # Merge justifications - ensure total length < 500
        llm_part = llm_score.justification[:150] if llm_score else "No LLM"
        rule_part = rule_score.justification[:150] if rule_score else "No rules"
        evo_part = evolution_score.justification[:150] if evolution_score else "No evolution"
        merged_justification = f"LLM: {llm_part}; Rules: {rule_part}; Evolution: {evo_part}"[:490]

        # Merge evidence spans
        combined_evidence = (
            llm_score.evidence_spans +
            rule_score.evidence_spans +
            evolution_score.evidence_spans
        )

        # Remove duplicates
        seen_spans = set()
        unique_evidence = []
        for span in combined_evidence:
            span_key = (span.start_idx, span.end_idx)
            if span_key not in seen_spans:
                seen_spans.add(span_key)
                unique_evidence.append(span)

        unique_evidence = unique_evidence[:10]

        # Merge metadata
        merged_metadata = {
            "analysis_type": "hybrid_triple",
            "llm_weight": llm_weight,
            "rule_weight": rule_weight,
            "evolution_weight": evolution_weight,
            "llm_score": llm_score.score,
            "rule_score": rule_score.score,
            "evolution_score": evolution_score.score,
            **(rule_score.metadata or {}),
            **(evolution_score.metadata or {}),
        }

        self.logger.info(
            f"Merged analysis: LLM={llm_score.score:.2f} (w={llm_weight}), "
            f"Rule={rule_score.score:.2f} (w={rule_weight}), "
            f"Evolution={evolution_score.score:.2f} (w={evolution_weight}), "
            f"Final={merged_score:.2f}"
        )

        return FactorScore(
            factor_name=FactorName.MIND_CHANGE,
            score=merged_score,
            confidence=merged_confidence,
            justification=merged_justification,
            evidence_spans=unique_evidence,
            agent_id=self.agent_id,
            metadata=merged_metadata
        )

    def _merge_rule_evolution(
        self,
        rule_score: FactorScore,
        evolution_score: FactorScore,
        transcript_text: str
    ) -> FactorScore:
        """
        Merge rule-based and evolution analyses when LLM fails.

        Args:
            rule_score: Score from rule-based analysis
            evolution_score: Score from evolution detection
            transcript_text: Full transcript for validation

        Returns:
            Merged FactorScore
        """
        # Reweight without LLM: 60% rules, 40% evolution
        rule_weight = 0.6
        evolution_weight = 0.4

        merged_score = (
            (rule_score.score * rule_weight) +
            (evolution_score.score * evolution_weight)
        )

        merged_confidence = (
            (rule_score.confidence * rule_weight) +
            (evolution_score.confidence * evolution_weight)
        )

        merged_justification = (
            f"Rules: {rule_score.justification[:90]}; "
            f"Evolution: {evolution_score.justification[:90]}"
        )[:200]

        # Merge evidence
        combined_evidence = rule_score.evidence_spans + evolution_score.evidence_spans
        seen_spans = set()
        unique_evidence = []
        for span in combined_evidence:
            span_key = (span.start_idx, span.end_idx)
            if span_key not in seen_spans:
                seen_spans.add(span_key)
                unique_evidence.append(span)

        unique_evidence = unique_evidence[:10]

        merged_metadata = {
            "analysis_type": "hybrid_rule_evolution",
            "rule_weight": rule_weight,
            "evolution_weight": evolution_weight,
            "rule_score": rule_score.score,
            "evolution_score": evolution_score.score,
            **(rule_score.metadata or {}),
            **(evolution_score.metadata or {}),
        }

        return FactorScore(
            factor_name=FactorName.MIND_CHANGE,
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
            f"MindChangeAgent("
            f"id={self.agent_id}, "
            f"llm_w={self.config.get('llm_weight', 0.5)}, "
            f"rule_w={self.config.get('rule_weight', 0.3)}, "
            f"evo_w={self.config.get('evolution_weight', 0.2)}"
            f")"
        )
