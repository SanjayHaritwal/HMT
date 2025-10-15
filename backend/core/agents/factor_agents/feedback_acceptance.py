"""
FeedbackAcceptance Agent - Evaluates receptiveness to constructive criticism.

This agent assesses how the candidate responds to feedback and criticism.
Combines LLM-based analysis with rule-based pattern matching for robust evaluation.

Scoring: 0-10 (higher score = more receptive to feedback = higher humility)
"""

import re
import logging
from typing import Dict, List, Tuple
from backend.core.agents.llm_agent import LLMAgent

logger = logging.getLogger(__name__)


class FeedbackAcceptanceAgent(LLMAgent):
    """
    Agent to evaluate receptiveness to constructive criticism and feedback.

    Positive indicators:
    - Actively seeks feedback
    - Expresses gratitude for criticism
    - Shows evidence of integrating feedback
    - Views feedback as learning opportunity
    - Non-defensive responses

    Negative indicators:
    - Defensive responses
    - Dismissing criticism
    - Justification without reflection
    - Blaming feedback giver
    - Refusing to acknowledge feedback value
    """

    # Positive feedback acceptance patterns
    RECEPTIVE_PATTERNS = {
        'gratitude': [
            r'\b(?:thank|appreciate|grateful|valued)\s+(?:the|their|your)?\s*(?:feedback|criticism|input|advice|suggestions?)',
            r'\b(?:really|very)?\s*(?:helpful|valuable|useful)\s+(?:feedback|criticism|input|advice)',
            r'\bgrateful\s+for\s+(?:the|that|their)\s+(?:perspective|input|criticism)',
            r'\bthank\s+(?:them|you|him|her)\s+for\s+(?:pointing|bringing|raising)',
            r'\bappreciated?\s+(?:their|the|that)\s+(?:honesty|candor|directness)',
        ],
        'integration': [
            r'\b(?:implemented|applied|adopted|incorporated|used)\s+(?:the|their|that)\s+(?:feedback|suggestion|advice)',
            r'\b(?:changed|modified|adjusted|improved)\s+(?:based\s+on|because\s+of|after)\s+(?:the|their)?\s*(?:feedback|criticism)',
            r'\bmade\s+changes?\s+(?:based\s+on|from|after)\s+(?:the|their)?\s*(?:feedback|input)',
            r'\b(?:took|followed|acted\s+on)\s+(?:the|their)?\s*(?:advice|suggestion|feedback)',
            r'\b(?:learned|grew|improved)\s+(?:from|through|because\s+of)\s+(?:the|their)?\s*(?:feedback|criticism)',
        ],
        'seeking': [
            r'\b(?:asked\s+for|sought|requested|welcomed?)\s+(?:feedback|criticism|input|advice)',
            r'\breached?\s+out\s+for\s+(?:feedback|input|advice|criticism)',
            r'\bactively\s+seek(?:s|ing)?\s+(?:feedback|criticism|input)',
            r'\b(?:want|need|value)\s+(?:honest|direct|constructive)?\s*(?:feedback|criticism|input)',
            r'\bopen\s+to\s+(?:feedback|criticism|suggestions?|input)',
        ],
        'learning_opportunity': [
            r'\b(?:learned|taught\s+me|showed\s+me|helped\s+me\s+(?:see|understand|realize))',
            r'\b(?:valuable|important)\s+(?:lesson|learning|insight|perspective)',
            r'\bopportunity\s+to\s+(?:learn|grow|improve|develop)',
            r'\bmade\s+me\s+(?:better|stronger|more\s+aware)',
            r'\b(?:eye-opening|enlightening|revealing)\s+(?:feedback|experience|criticism)',
        ],
        'non_defensive': [
            r'\bthey\s+(?:were\s+)?right\b',
            r'\b(?:fair|valid|legitimate)\s+(?:point|criticism|concern|feedback)',
            r'\b(?:should\s+have|could\s+have)\s+(?:done|handled|approached)\s+(?:it\s+)?(?:differently|better)',
            r'\bneed(?:ed)?\s+to\s+hear\s+(?:that|it|this)',
            r'\b(?:accept|acknowledge)\s+(?:the|that|their)\s+(?:criticism|feedback|point)',
        ]
    }

    # Negative defensive/dismissive patterns
    DEFENSIVE_PATTERNS = {
        'dismissive': [
            r'\b(?:don\'t|didn\'t)\s+(?:agree|buy|accept|believe)\s+(?:with\s+)?(?:the|their|that)\s+(?:feedback|criticism)',
            r'\b(?:ignored|dismissed|disregarded)\s+(?:the|their|that)\s+(?:feedback|criticism|comment)',
            r'\b(?:irrelevant|unfair|unjust|wrong|invalid)\s+(?:feedback|criticism|assessment)',
            r'\bthey\s+(?:were\s+)?(?:wrong|mistaken|off\s+base|didn\'t\s+understand)',
            r'\b(?:not\s+)?helpful\s+(?:feedback|criticism|at\s+all)',
        ],
        'implicit_resistance': [
            # Indirect/subtle resistance to learning and feedback (lighter penalty)
            r'\b(?:training|courses?|learning|development)\s+(?:are|is)\s+(?:really\s+)?for\s+(?:people\s+who|those\s+who|others)',
            r'\bI\'?m\s+past\s+that\s+stage\b',
            r'\b(?:don\'t|doesn\'t)\s+need\s+(?:training|courses?|coaching|mentoring|feedback|advice)\b',
            r'\b(?:already\s+)?(?:know|learned)\s+(?:everything|all\s+(?:I|there\s+is)\s+(?:to\s+)?know)',
            r'\bnothing\s+(?:left\s+)?to\s+learn\b',
            r'\b(?:beyond|above)\s+(?:that|needing)\s+(?:training|courses?|feedback)\b',
        ],
        'justification': [
            r'\b(?:but|however|though)\s+(?:I|we)\s+(?:had\s+to|needed\s+to|were\s+forced)',
            r'\bthey\s+(?:don\'t|didn\'t)\s+(?:understand|know|see|realize)\s+(?:the\s+)?(?:context|situation|constraints?)',
            r'\b(?:only|just)\s+(?:saying|doing)\s+that\s+(?:because|to)',
            r'\b(?:defended|justified|explained\s+away)\s+(?:my|our)\s+(?:position|actions?|decision)',
            r'\btried\s+to\s+explain\s+(?:why\s+)?(?:I|we)\s+(?:were\s+)?(?:right|correct)',
        ],
        'blame_giver': [
            r'\bthey\s+(?:just\s+)?(?:want|wanted)\s+to\s+(?:criticize|attack|undermine)',
            r'\b(?:personal|political)\s+(?:agenda|attack|motivation)',
            r'\b(?:jealous|envious|threatened)\s+by\s+(?:me|my|our)',
            r'\bthey\s+have\s+(?:it\s+out\s+for|a\s+grudge\s+against)\s+(?:me|us)',
            r'\bbiased\s+(?:against|feedback|criticism)',
        ],
        'refusal': [
            r'\b(?:refused|won\'t|wouldn\'t)\s+(?:to\s+)?(?:accept|acknowledge|consider)\s+(?:the|their)?\s*(?:feedback|criticism)',
            r'\b(?:not|never)\s+(?:going\s+to\s+)?change\s+(?:based\s+on|because\s+of)\s+(?:that|their)\s+(?:feedback|opinion)',
            r'\bstuck\s+to\s+my\s+(?:guns|position|approach)',
            r'\b(?:don\'t|won\'t)\s+listen\s+to\s+(?:that|their|negative)\s+(?:feedback|criticism)',
            r'\bignored?\s+(?:the|their|that)\s+(?:feedback|criticism|advice)',
        ]
    }

    def __init__(
        self,
        agent_id: str = "feedback_acceptance_agent",
        llm_client = None,
        config: Dict = None
    ):
        from backend.models.schemas import FactorName

        # Set default config
        default_config = {
            "llm_weight": 0.6,
            "rule_weight": 0.4,
            "min_confidence": 0.3,
            "model": "gpt-5-mini",  # FIXED: OpenAI format, not OpenRouter
            "temperature": 1.0,  # gpt-5-mini only supports 1.0
                "max_tokens": 5000  # INCREASED for reasoning model
        }

        # Merge with provided config
        merged_config = {**default_config, **(config or {})}

        super().__init__(
            agent_id=agent_id,
            factors=[FactorName.FEEDBACK_ACCEPTANCE],
            llm_client=llm_client,
            config=merged_config
        )

        # Compile patterns for efficiency
        self.receptive_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.RECEPTIVE_PATTERNS.items()
        }

        self.defensive_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.DEFENSIVE_PATTERNS.items()
        }

        logger.info("FeedbackAcceptanceAgent initialized")

    def _count_pattern_matches(self, text: str, pattern_dict: Dict[str, List]) -> Dict[str, int]:
        """Count matches for each pattern category."""
        counts = {}
        for category, patterns in pattern_dict.items():
            count = sum(1 for pattern in patterns if pattern.search(text))
            if count > 0:
                counts[category] = count
        return counts

    def _extract_pattern_based_evidence(self, text: str, max_spans: int = 10) -> List[str]:
        """Extract evidence spans using pattern matching for rule-based analysis."""
        evidence = []

        # Collect all patterns
        all_patterns = []
        for patterns in self.receptive_compiled.values():
            all_patterns.extend(patterns)
        for patterns in self.defensive_compiled.values():
            all_patterns.extend(patterns)

        # Find matches
        for pattern in all_patterns:
            matches = pattern.finditer(text)
            for match in matches:
                # Get surrounding context (up to 100 chars before and after)
                start = max(0, match.start() - 100)
                end = min(len(text), match.end() + 100)
                span = text[start:end].strip()

                if span and span not in evidence:
                    evidence.append(span)
                    if len(evidence) >= max_spans:
                        return evidence

        return evidence

    def _extract_feedback_examples(self, text: str, metadata: Dict) -> List[str]:
        """Extract specific feedback examples mentioned."""
        examples = []

        # Patterns for feedback examples
        example_patterns = [
            r'(?:feedback|criticism|advice)\s+(?:was|about|regarding)\s+([^.!?]{10,100})',
            r'(?:told|said|suggested|mentioned)\s+(?:that|to)\s+([^.!?]{10,100})',
            r'(?:pointed\s+out|noted|observed)\s+that\s+([^.!?]{10,100})',
        ]

        for pattern_str in example_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            matches = pattern.finditer(text)
            for match in matches:
                example = match.group(1).strip()
                if example and len(example) > 15:  # Meaningful examples
                    examples.append(example)
                    if len(examples) >= 5:  # Limit to 5 examples
                        return examples

        return examples

    def _calculate_rule_score(self, text: str) -> Tuple[float, Dict]:
        """Calculate score based on pattern matching rules."""

        # Count pattern matches
        receptive_counts = self._count_pattern_matches(text, self.receptive_compiled)
        defensive_counts = self._count_pattern_matches(text, self.defensive_compiled)

        # Calculate receptive score (0-10)
        # Start slightly below neutral (4.5) - no signals = slightly negative for humility
        receptive_score = 4.5

        # Add points for receptive behaviors
        gratitude_count = receptive_counts.get('gratitude', 0)
        integration_count = receptive_counts.get('integration', 0)
        seeking_count = receptive_counts.get('seeking', 0)
        learning_count = receptive_counts.get('learning_opportunity', 0)
        non_defensive_count = receptive_counts.get('non_defensive', 0)

        receptive_score += min(gratitude_count * 1.0, 2.0)  # Max +2
        receptive_score += min(integration_count * 1.5, 2.5)  # Max +2.5 (integration is strong signal)
        receptive_score += min(seeking_count * 1.0, 1.5)  # Max +1.5
        receptive_score += min(learning_count * 0.8, 1.5)  # Max +1.5
        receptive_score += min(non_defensive_count * 0.8, 1.5)  # Max +1.5

        # Subtract points for defensive behaviors
        dismissive_count = defensive_counts.get('dismissive', 0)
        implicit_resistance_count = defensive_counts.get('implicit_resistance', 0)
        justification_count = defensive_counts.get('justification', 0)
        blame_giver_count = defensive_counts.get('blame_giver', 0)
        refusal_count = defensive_counts.get('refusal', 0)

        receptive_score -= min(dismissive_count * 2.0, 4.0)  # Max -4 (explicit dismissal)
        receptive_score -= min(implicit_resistance_count * 1.2, 2.5)  # Max -2.5 (implicit/subtle)
        receptive_score -= min(justification_count * 1.5, 3.0)  # Max -3
        receptive_score -= min(blame_giver_count * 2.5, 4.0)  # Max -4 (very negative)
        receptive_score -= min(refusal_count * 2.0, 3.0)  # Max -3

        # Clamp to 0-10
        receptive_score = max(0.0, min(10.0, receptive_score))

        # Build metadata
        metadata = {
            'receptive_patterns': receptive_counts,
            'defensive_patterns': defensive_counts,
            'gratitude_count': gratitude_count,
            'integration_count': integration_count,
            'seeking_count': seeking_count,
            'learning_opportunity_count': learning_count,
            'non_defensive_count': non_defensive_count,
            'dismissive_count': dismissive_count,
            'implicit_resistance_count': implicit_resistance_count,
            'justification_count': justification_count,
            'blame_giver_count': blame_giver_count,
            'refusal_count': refusal_count,
            'total_receptive': sum(receptive_counts.values()),
            'total_defensive': sum(defensive_counts.values()),
        }

        # Extract feedback examples
        feedback_examples = self._extract_feedback_examples(text, metadata)
        if feedback_examples:
            metadata['feedback_examples'] = feedback_examples

        # Extract evidence spans using pattern matching
        evidence = self._extract_pattern_based_evidence(text)
        if evidence:
            metadata['evidence_spans'] = evidence

        return receptive_score, metadata

    async def analyze_with_llm(self, question: str, transcript: str) -> Dict:
        """
        Get LLM-based analysis using parent class.

        Args:
            question: Interview question
            transcript: Candidate's response

        Returns:
            Dict with LLM analysis results
        """
        try:
            # Create AnalysisRequest for parent class
            from backend.models.schemas import AnalysisRequest, InterviewQuestion, TranscriptSegment, FactorName

            request = AnalysisRequest(
                session_id="llm_analysis",
                question=InterviewQuestion(
                    question_id="q1",
                    question_text=question if len(question) >= 10 else question.ljust(10),
                    factors_targeted=[FactorName.FEEDBACK_ACCEPTANCE]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript if transcript and transcript.strip() else "No response"
                )],
                factors_to_analyze=[FactorName.FEEDBACK_ACCEPTANCE]
            )

            # Call parent's analyze method
            response = await super().analyze(request)

            if response.factor_scores:
                factor_score = response.factor_scores[0]
                return {
                    'score': factor_score.score,
                    'confidence': factor_score.confidence,
                    'justification': factor_score.justification,
                    'evidence': [{'text': e.text, 'start': e.start_idx, 'end': e.end_idx}
                                for e in factor_score.evidence_spans],
                    'metadata': factor_score.metadata or {}
                }
            else:
                # Return neutral defaults if LLM analysis failed
                return {
                    'score': 5.0,
                    'confidence': 0.0,
                    'justification': 'LLM analysis failed',
                    'evidence': [],
                    'metadata': {}
                }

        except Exception as e:
            logger.warning(f"LLM analysis failed: {e}")
            # Return neutral defaults on error
            return {
                'score': 5.0,
                'confidence': 0.0,
                'justification': f'Analysis failed: {str(e)}',
                'evidence': [],
                'metadata': {}
            }

    async def analyze(self, question: str, transcript: str) -> Dict:
        """
        Analyze feedback acceptance in the transcript.

        Args:
            question: The interview question asked
            transcript: The candidate's response transcript

        Returns:
            Dict with score, confidence, justification, and metadata
        """
        try:
            # Get LLM analysis
            llm_result = await self.analyze_with_llm(question, transcript)
            llm_score = llm_result.get('score', 5.0)
            llm_confidence = llm_result.get('confidence', 0.5)
            llm_justification = llm_result.get('justification', '')

            # Get rule-based analysis
            rule_score, rule_metadata = self._calculate_rule_score(transcript)

            # Weighted average: 60% LLM, 40% rules
            final_score = (llm_score * 0.6) + (rule_score * 0.4)

            # Preserve strong POSITIVE rule scores (excellent receptiveness)
            if rule_score >= 7.5 and final_score < rule_score:
                logger.debug(
                    "[feedback_acceptance] Preserving strong POSITIVE rule score %.2f over blended %.2f",
                    rule_score,
                    final_score,
                )
                final_score = rule_score
                llm_confidence = max(llm_confidence, 0.75)

            # CRITICAL FIX: Preserve strong TERRIBLE rule scores (resistance detection)
            elif rule_score <= 3.5 and final_score > rule_score:
                logger.info(
                    f"[feedback_acceptance] Preserving strong TERRIBLE rule score {rule_score:.2f} over blended {final_score:.2f}"
                )
                final_score = rule_score

            final_score = round(final_score, 2)

            # Combine metadata
            combined_metadata = {
                'llm_score': llm_score,
                'rule_score': rule_score,
                'llm_confidence': llm_confidence,
                **rule_metadata
            }

            # Enhanced justification
            justification = f"{llm_justification}\n\nRule-based analysis: "
            if combined_metadata.get('total_receptive', 0) > combined_metadata.get('total_defensive', 0):
                justification += f"Found {combined_metadata['total_receptive']} receptive indicators vs {combined_metadata.get('total_defensive', 0)} defensive indicators. "
            elif combined_metadata.get('total_defensive', 0) > 0:
                justification += f"Found {combined_metadata.get('total_defensive', 0)} defensive indicators vs {combined_metadata.get('total_receptive', 0)} receptive indicators. "

            # Highlight key patterns
            if combined_metadata.get('integration_count', 0) > 0:
                justification += f"Candidate shows {combined_metadata['integration_count']} instance(s) of implementing feedback. "
            if combined_metadata.get('seeking_count', 0) > 0:
                justification += f"Actively seeks feedback ({combined_metadata['seeking_count']} instance(s)). "
            if combined_metadata.get('dismissive_count', 0) > 0:
                justification += f"WARNING: {combined_metadata['dismissive_count']} dismissive response(s) detected. "
            if combined_metadata.get('implicit_resistance_count', 0) > 0:
                justification += f"NOTE: {combined_metadata['implicit_resistance_count']} implicit resistance signal(s) detected. "
            if combined_metadata.get('blame_giver_count', 0) > 0:
                justification += f"WARNING: {combined_metadata['blame_giver_count']} instance(s) of blaming feedback giver. "

            result = {
                'score': final_score,
                'confidence': llm_confidence,
                'justification': justification.strip(),
                'metadata': combined_metadata,
                'evidence': llm_result.get('evidence', [])
            }

            logger.info(f"FeedbackAcceptance analysis complete: score={final_score}, "
                       f"receptive={combined_metadata.get('total_receptive', 0)}, "
                       f"defensive={combined_metadata.get('total_defensive', 0)}")

            return result

        except Exception as e:
            logger.error(f"Error in FeedbackAcceptance analysis: {str(e)}")
            return {
                'score': 5.0,
                'confidence': 0.0,
                'justification': f"Analysis failed: {str(e)}",
                'metadata': {'error': str(e)},
                'evidence': []
            }
