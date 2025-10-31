# """
# PraiseHandling Agent - Evaluates how gracefully the candidate handles compliments.

# This agent assesses how the candidate responds to praise and recognition.
# Combines LLM-based analysis with rule-based pattern matching for robust evaluation.

# Scoring: 0-10 (higher score = more graceful/humble handling of praise = higher humility)
# """

# import re
# import logging
# from typing import Dict, List, Tuple
# from backend.core.agents.llm_agent import LLMAgent

# logger = logging.getLogger(__name__)


# class PraiseHandlingAgent(LLMAgent):
#     """
#     Agent to evaluate how gracefully the candidate handles compliments and praise.

#     Positive indicators:
#     - Deflects credit to team/others
#     - Acknowledges context and support
#     - Maintains humble perspective
#     - Focuses on learning/growth from success
#     - Recognizes luck or fortunate circumstances
#     - Shares credit appropriately

#     Negative indicators:
#     - Eagerly accepts all credit
#     - Inflates achievements when praised
#     - Doesn't acknowledge team/others
#     - False modesty ("I'm terrible, actually")
#     - Fishing for more compliments
#     """

#     # Positive graceful handling patterns
#     GRACEFUL_PATTERNS = {
#         'team_deflection': [
#             r'\b(?:it\s+was|was\s+really|mostly)\s+(?:the\s+)?(?:team|they|we|everyone|my\s+colleagues?)',
#             r'\b(?:couldn\'t\s+have|wouldn\'t\s+have)\s+done\s+it\s+without\s+(?:the\s+team|them|their\s+help|everyone)',
#             r'\b(?:team|they|we|everyone)\s+(?:deserves?|should\s+get)\s+(?:the\s+)?(?:credit|recognition|praise)',
#             r'\bshare\s+(?:the\s+)?(?:credit|recognition)\s+with\s+(?:my\s+)?(?:team|colleagues?|everyone)',
#             r'\b(?:lucky|fortunate)\s+to\s+(?:have|work\s+with)\s+(?:such\s+a\s+)?(?:great\s+)?(?:team|colleagues?)',
#             r'\b(?:redirect|deflect)(?:ed|ing)?\s+(?:the\s+)?(?:credit|recognition|praise)\s+to',
#             r'\b(?:felt|feels?)\s+(?:wrong|uncomfortable|awkward)\s+(?:accepting|taking)\s+(?:it|credit|recognition)\s+(?:alone|by myself)',
#             r'\brepresents?\s+(?:the\s+)?(?:work|effort|contribution)\s+of\s+(?:everyone|the\s+team|\d+\s+people)',
#             r'\b(?:really|truly|actually)\s+(?:the\s+)?(?:team\'s|everyone\'s)\s+(?:success|achievement|win)',
#         ],
#         'context_acknowledgment': [
#             r'\b(?:had\s+)?(?:good|great|excellent|strong)\s+(?:support|help|guidance|mentorship)',
#             r'\b(?:benefited|learned)\s+from\s+(?:working\s+with|my\s+)?(?:mentors?|colleagues?|team|experienced\s+people)',
#             r'\b(?:right\s+)?(?:place|time|opportunity|circumstances?)',
#             r'\b(?:favorable|supportive|helpful)\s+(?:conditions?|environment|circumstances?|context)',
#             r'\bstood\s+on\s+the\s+shoulders\s+of',
#         ],
#         'humble_perspective': [
#             r'\b(?:still|always)\s+(?:learning|improving|growing|have\s+more\s+to\s+learn)',
#             r'\b(?:there\'s|so)\s+(?:much|still\s+a\s+lot)\s+(?:more\s+)?(?:to\s+)?(?:learn|improve|do|achieve)',
#             r'\b(?:just|simply)\s+(?:did\s+)?(?:my\s+)?(?:job|part|what\s+was\s+needed)',
#             r'\b(?:small|modest|humble)\s+(?:contribution|part|role)',
#             r'\b(?:one\s+of|part\s+of)\s+(?:many|the\s+team)',
#         ],
#         'growth_focus': [
#             r'\blearned\s+(?:a\s+lot|so\s+much)\s+from\s+(?:the|this|that)\s+(?:experience|project|challenge)',
#             r'\b(?:helped\s+me|made\s+me)\s+(?:grow|learn|improve|better|stronger)',
#             r'\bfocus(?:ed)?\s+on\s+(?:learning|growth|improvement|getting\s+better)',
#             r'\b(?:next\s+time|moving\s+forward)\s+(?:I\'ll|I\s+can|I\s+want\s+to)\s+(?:do\s+)?(?:better|improve)',
#         ],
#         'appropriate_acceptance': [
#             r'\bthank\s+you(?:\s+for\s+(?:saying|noticing|recognizing))?',
#             r'\b(?:appreciate|grateful\s+for)\s+(?:the\s+)?(?:recognition|kind\s+words|feedback)',
#             r'\b(?:proud|happy|pleased)\s+(?:of|with)\s+(?:what\s+)?(?:we|the\s+team)\s+(?:achieved|accomplished)',
#             r'\bglad\s+(?:it|the\s+work)\s+(?:was\s+)?(?:helpful|valuable|useful)',
#         ]
#     }

#     # Negative self-aggrandizing or false modesty patterns
#     NEGATIVE_PATTERNS = {
#         'credit_grabbing': [
#             r'\b(?:yes|absolutely|definitely|exactly)(?:,)?\s+(?:I|my)\s+(?:did|was|made|achieved)',
#             r'\b(?:I|my)\s+(?:single-handedly|alone|by\s+myself|independently)\s+(?:did|achieved|accomplished|built)',
#             r'\bthat\'s\s+(?:right|correct|true)(?:,)?\s+(?:I|my)',
#             r'\b(?:I\'m|I\s+am)\s+(?:the\s+)?(?:best|top|leading|premier)\s+(?:at|in)',
#             r'\bonly\s+I\s+(?:could|can)\s+(?:have\s+)?(?:done|achieved)',
#         ],
#         'achievement_inflation': [
#             r'\band\s+(?:actually|also|even)\s+(?:I|my)\s+(?:did|achieved|accomplished)\s+(?:more|better)',
#             r'\bnot\s+just\s+(?:that|X)(?:,)?\s+(?:but\s+)?(?:I|my)\s+(?:also|even)',
#             r'\bthat\'s\s+(?:nothing|just\s+the\s+start)(?:,)?\s+(?:I|my)\s+(?:also|even|actually)',
#             r'\b(?:forgot|didn\'t\s+mention)\s+(?:I|my)\s+(?:also|even)',
#         ],
#         'false_modesty': [
#             r'\b(?:I\'m|I\s+am)\s+(?:terrible|awful|horrible|not\s+good)\s+at\s+(?:this|it|everything)',
#             r'\b(?:I|my)\s+(?:don\'t\s+deserve|not\s+worthy\s+of)\s+(?:this|the\s+praise|recognition)',
#             r'\b(?:I|my)\s+(?:got\s+)?(?:lucky|was\s+just\s+lucky)(?:\s+is\s+all)?$',  # Pure luck, no skill
#             r'\b(?:anyone|everybody)\s+could\s+(?:have\s+)?done\s+(?:it|this|that)$',  # Excessive self-deprecation
#         ],
#         'fishing': [
#             r'\b(?:I|my)\s+(?:guess|suppose|think)\s+(?:I|my)\s+(?:did\s+)?(?:okay|alright|decent)',
#             r'\b(?:was\s+it|did\s+I)\s+(?:really\s+)?(?:good|okay|alright)\?',
#             r'\b(?:you\s+really\s+)?think\s+(?:so|that)\?',
#             r'\btell\s+me\s+more\s+about\s+(?:what|how)\s+(?:you\s+)?(?:liked|thought)',
#         ]
#     }

#     def __init__(
#         self,
#         agent_id: str = "praise_handling_agent",
#         llm_client = None,
#         config: Dict = None
#     ):
#         from backend.models.schemas import FactorName

#         # Set default config
#         default_config = {
#             "llm_weight": 0.6,
#             "rule_weight": 0.4,
#             "min_confidence": 0.3,
#             "model": "gpt-5-mini",  # FIXED: OpenAI format, not OpenRouter
#             "temperature": 1.0,  # gpt-5-mini only supports 1.0
#                 "max_tokens": 5000  # INCREASED for reasoning model
#         }

#         # Merge with provided config
#         merged_config = {**default_config, **(config or {})}

#         super().__init__(
#             agent_id=agent_id,
#             factors=[FactorName.PRAISE_HANDLING],
#             llm_client=llm_client,
#             config=merged_config
#         )

#         # Compile patterns for efficiency
#         self.graceful_compiled = {
#             category: [re.compile(pattern, re.IGNORECASE)
#                       for pattern in patterns]
#             for category, patterns in self.GRACEFUL_PATTERNS.items()
#         }

#         self.negative_compiled = {
#             category: [re.compile(pattern, re.IGNORECASE)
#                       for pattern in patterns]
#             for category, patterns in self.NEGATIVE_PATTERNS.items()
#         }

#         logger.info("PraiseHandlingAgent initialized")

#     def _count_pattern_matches(self, text: str, pattern_dict: Dict[str, List]) -> Dict[str, int]:
#         """Count matches for each pattern category."""
#         counts = {}
#         for category, patterns in pattern_dict.items():
#             count = sum(1 for pattern in patterns if pattern.search(text))
#             if count > 0:
#                 counts[category] = count
#         return counts

#     def _extract_pattern_based_evidence(self, text: str, max_spans: int = 10) -> List[str]:
#         """Extract evidence spans using pattern matching for rule-based analysis."""
#         evidence = []

#         # Collect all patterns
#         all_patterns = []
#         for patterns in self.graceful_compiled.values():
#             all_patterns.extend(patterns)
#         for patterns in self.negative_compiled.values():
#             all_patterns.extend(patterns)

#         # Find matches
#         for pattern in all_patterns:
#             matches = pattern.finditer(text)
#             for match in matches:
#                 # Get surrounding context (up to 100 chars before and after)
#                 start = max(0, match.start() - 100)
#                 end = min(len(text), match.end() + 100)
#                 span = text[start:end].strip()

#                 if span and span not in evidence:
#                     evidence.append(span)
#                     if len(evidence) >= max_spans:
#                         return evidence

#         return evidence

#     def _detect_praise_scenario(self, transcript: str) -> Dict[str, any]:
#         """
#         CRITICAL: Detect if transcript describes receiving praise/recognition.
#         This prevents the 0% accuracy issue by detecting false positives.

#         Returns:
#             {
#                 'has_praise': bool,
#                 'has_deflection': bool,
#                 'has_promotion': bool,
#                 'signal_count': int
#             }
#         """
#         transcript_lower = transcript.lower()

#         # Praise reception signals (MUST be present for this to be a praise scenario)
#         praise_signals = [
#             "praised", "complimented", "thanked", "recognized", "awarded",
#             "appreciated", "acknowledged", "congratulated", "commended",
#             "they said", "told me i", "feedback was positive", "received recognition",
#             "won an award", "got the award", "manager said", "people told me",
#             "received compliment", "got praise"
#         ]

#         # Deflection signals (good humble handling)
#         deflection_signals = [
#             "team effort", "thanks to", "couldn't have done without",
#             "they did", "we all", "credit to", "they deserve",
#             "it was really", "luck", "fortunate", "good timing",
#             "helped by", "supported by", "team success"
#         ]

#         # Self-promotion signals (poor handling)
#         promotion_signals = [
#             "i'm proud", "my achievement", "i did", "i accomplished",
#             "shows my", "proves i", "best", "exceptional",
#             "single-handedly", "all me", "only i"
#         ]

#         # Check for praise scenario
#         has_praise = any(signal in transcript_lower for signal in praise_signals)

#         # Check for handling behaviors
#         has_deflection = any(signal in transcript_lower for signal in deflection_signals)
#         has_promotion = any(signal in transcript_lower for signal in promotion_signals)

#         signal_count = (
#             (1 if has_praise else 0) +
#             (1 if has_deflection else 0) +
#             (1 if has_promotion else 0)
#         )

#         return {
#             "has_praise": has_praise,
#             "has_deflection": has_deflection,
#             "has_promotion": has_promotion,
#             "signal_count": signal_count
#         }

#     def _extract_praise_contexts(self, text: str) -> List[str]:
#         """Extract contexts where praise is mentioned."""
#         contexts = []

#         # Patterns for praise contexts
#         context_patterns = [
#             r'(?:when|after)\s+(?:I|we)\s+(?:received|got|heard)\s+(?:praise|recognition|compliment|award)',
#             r'(?:told|said)\s+(?:I|we)\s+(?:did\s+)?(?:great|excellent|amazing|good)\s+(?:job|work)',
#             r'(?:praised|complimented|recognized)\s+(?:me|us|my|our)\s+for',
#             r'(?:award|recognition|accolade)\s+for',
#         ]

#         for pattern_str in context_patterns:
#             pattern = re.compile(pattern_str, re.IGNORECASE)
#             matches = pattern.finditer(text)
#             for match in matches:
#                 # Get surrounding context
#                 start = max(0, match.start() - 50)
#                 end = min(len(text), match.end() + 150)
#                 context = text[start:end].strip()
#                 if context and len(context) > 20:
#                     contexts.append(context)
#                     if len(contexts) >= 5:
#                         return contexts

#         return contexts

#     def _calculate_rule_score(self, text: str) -> Tuple[float, Dict]:
#         """Calculate score based on pattern matching rules."""

#         # Count pattern matches
#         graceful_counts = self._count_pattern_matches(text, self.graceful_compiled)
#         negative_counts = self._count_pattern_matches(text, self.negative_compiled)

#         # Calculate grace score (0-10) - IMPROVED for better differentiation
#         grace_score = 5.0  # Start neutral

#         # Add points for graceful behaviors - INCREASED multipliers
#         team_deflection_count = graceful_counts.get('team_deflection', 0)
#         context_count = graceful_counts.get('context_acknowledgment', 0)
#         humble_count = graceful_counts.get('humble_perspective', 0)
#         growth_count = graceful_counts.get('growth_focus', 0)
#         appropriate_count = graceful_counts.get('appropriate_acceptance', 0)

#         # INCREASED multipliers to reach 9+ for strong signals
#         grace_score += min(team_deflection_count * 2.5, 4.5)  # Max +4.5 (was 3.0) - strongest signal
#         grace_score += min(context_count * 1.5, 2.5)  # Max +2.5 (was 2.0)
#         grace_score += min(humble_count * 2.0, 3.5)  # Max +3.5 (was 2.5)
#         grace_score += min(growth_count * 1.5, 2.5)  # Max +2.5 (was 1.5)
#         grace_score += min(appropriate_count * 1.0, 2.0)  # Max +2.0 (was 1.0)

#         # BONUS: Multiple strong patterns = exceptional praise handling
#         total_graceful = sum(graceful_counts.values())
#         if total_graceful >= 5:
#             grace_score += 1.5  # Bonus for 5+ graceful indicators
#         elif total_graceful >= 3:
#             grace_score += 0.8  # Bonus for 3-4 graceful indicators

#         # Subtract points for negative behaviors
#         credit_grabbing_count = negative_counts.get('credit_grabbing', 0)
#         inflation_count = negative_counts.get('achievement_inflation', 0)
#         false_modesty_count = negative_counts.get('false_modesty', 0)
#         fishing_count = negative_counts.get('fishing', 0)

#         grace_score -= min(credit_grabbing_count * 2.5, 4.0)  # Max -4
#         grace_score -= min(inflation_count * 2.0, 3.0)  # Max -3
#         grace_score -= min(false_modesty_count * 1.5, 3.0)  # Max -3
#         grace_score -= min(fishing_count * 1.0, 2.0)  # Max -2

#         # Clamp to 0-10
#         grace_score = max(0.0, min(10.0, grace_score))

#         # Build metadata
#         metadata = {
#             'graceful_patterns': graceful_counts,
#             'negative_patterns': negative_counts,
#             'team_deflection_count': team_deflection_count,
#             'context_acknowledgment_count': context_count,
#             'humble_perspective_count': humble_count,
#             'growth_focus_count': growth_count,
#             'appropriate_acceptance_count': appropriate_count,
#             'credit_grabbing_count': credit_grabbing_count,
#             'achievement_inflation_count': inflation_count,
#             'false_modesty_count': false_modesty_count,
#             'fishing_count': fishing_count,
#             'total_graceful': sum(graceful_counts.values()),
#             'total_negative': sum(negative_counts.values()),
#         }

#         metadata['grace_confidence'] = min(1.0, 0.6 + 0.05 * metadata['total_graceful'])

#         # Extract praise contexts
#         praise_contexts = self._extract_praise_contexts(text)
#         if praise_contexts:
#             metadata['praise_contexts'] = praise_contexts

#         # Extract evidence spans using pattern matching
#         evidence = self._extract_pattern_based_evidence(text)
#         if evidence:
#             metadata['evidence_spans'] = evidence

#         return grace_score, metadata

#     async def analyze_with_llm(self, question: str, transcript: str) -> Dict:
#         """
#         Get LLM-based analysis using parent class.

#         Args:
#             question: Interview question
#             transcript: Candidate's response

#         Returns:
#             Dict with LLM analysis results
#         """
#         try:
#             # Create AnalysisRequest for parent class
#             from backend.models.schemas import AnalysisRequest, InterviewQuestion, TranscriptSegment, FactorName

#             request = AnalysisRequest(
#                 session_id="llm_analysis",
#                 question=InterviewQuestion(
#                     question_id="q1",
#                     question_text=question if len(question) >= 10 else question.ljust(10),
#                     factors_targeted=[FactorName.PRAISE_HANDLING]
#                 ),
#                 transcript=[TranscriptSegment(
#                     speaker="candidate",
#                     text=transcript if transcript and transcript.strip() else "No response"
#                 )],
#                 factors_to_analyze=[FactorName.PRAISE_HANDLING]
#             )

#             # Call parent's analyze method
#             response = await super().analyze(request)

#             if response.factor_scores:
#                 factor_score = response.factor_scores[0]
#                 return {
#                     'score': factor_score.score,
#                     'confidence': factor_score.confidence,
#                     'justification': factor_score.justification,
#                     'evidence': [{'text': e.text, 'start': e.start_idx, 'end': e.end_idx}
#                                 for e in factor_score.evidence_spans],
#                     'metadata': factor_score.metadata or {}
#                 }
#             else:
#                 # Return neutral defaults if LLM analysis failed
#                 return {
#                     'score': 5.0,
#                     'confidence': 0.0,
#                     'justification': 'LLM analysis failed',
#                     'evidence': [],
#                     'metadata': {}
#                 }

#         except Exception as e:
#             logger.warning(f"LLM analysis failed: {e}")
#             # Return neutral defaults on error
#             return {
#                 'score': 5.0,
#                 'confidence': 0.0,
#                 'justification': f'Analysis failed: {str(e)}',
#                 'evidence': [],
#                 'metadata': {}
#             }

#     async def analyze(self, question: str, transcript: str) -> Dict:
#         """
#         Analyze praise handling in the transcript.

#         Args:
#             question: The interview question asked
#             transcript: The candidate's response transcript

#         Returns:
#             Dict with score, confidence, justification, and metadata
#         """
#         try:
#             # STEP 1: CRITICAL - Detect if praise scenario exists FIRST
#             detection = self._detect_praise_scenario(transcript)

#             # STEP 2: If NO praise scenario mentioned, return neutral immediately
#             # This fixes the 0% accuracy issue (false positives on general accomplishments)
#             if not detection["has_praise"]:
#                 logger.info(
#                     "[praise_handling] NO praise scenario detected - returning neutral 5.0"
#                 )
#                 return {
#                     'score': 5.0,
#                     'confidence': 0.8,
#                     'justification': "No praise/recognition scenario mentioned in transcript. "
#                                    "Off-topic or describing accomplishments without receiving praise.",
#                     'metadata': {
#                         'detection': detection,
#                         'total_graceful': 0,
#                         'total_negative': 0
#                     },
#                     'evidence': []
#                 }

#             # STEP 3: Praise scenario detected - quick score based on signals
#             if detection["has_deflection"] and not detection["has_promotion"]:
#                 base_estimate = 8.0  # Good deflection
#             elif detection["has_promotion"]:
#                 base_estimate = 3.0  # Self-promotion
#             else:
#                 base_estimate = 5.5  # Simple acceptance

#             logger.info(
#                 f"[praise_handling] Praise scenario detected. "
#                 f"Deflection={detection['has_deflection']}, "
#                 f"Promotion={detection['has_promotion']}, "
#                 f"Base estimate={base_estimate}"
#             )

#             # STEP 4: Get LLM analysis for refinement
#             llm_result = await self.analyze_with_llm(question, transcript)
#             llm_score = llm_result.get('score', 5.0)
#             llm_confidence = llm_result.get('confidence', 0.5)
#             llm_justification = llm_result.get('justification', '')

#             force_rule_override = bool(
#                 llm_confidence <= 0.05 and
#                 (not llm_justification or 'failed' in llm_justification.lower())
#             )

#             # Get rule-based analysis
#             rule_score, rule_metadata = self._calculate_rule_score(transcript)

#             if force_rule_override:
#                 logger.debug("[praise_handling] LLM returned neutral/failed result – falling back to rule score")
#                 llm_score = rule_score
#                 llm_confidence = max(0.7, rule_metadata.get('grace_confidence', 0.7))
#                 llm_justification = 'Rule-based analysis used due to unavailable LLM signal.'

#             # Weighted average: 50% LLM, 50% rules (increased rule weight for better pattern detection)
#             final_score = (llm_score * 0.5) + (rule_score * 0.5)

#             # CRITICAL: Preserve strong rule scores (lowered threshold from 7.5 to 7.0)
#             if rule_score >= 7.0 and final_score < rule_score:
#                 logger.debug(
#                     "[praise_handling] Preserving strong rule score %.2f over blended %.2f",
#                     rule_score,
#                     final_score,
#                 )
#                 final_score = rule_score
#                 llm_confidence = max(llm_confidence, 0.80)

#             # Also preserve strong LLM scores when rules pull them down
#             elif llm_score >= 8.5 and final_score < llm_score - 0.5:
#                 logger.debug(
#                     "[praise_handling] Preserving excellent LLM score %.2f over blended %.2f (rule=%.2f)",
#                     llm_score,
#                     final_score,
#                     rule_score
#                 )
#                 final_score = max(final_score, llm_score - 0.3)  # Allow small pull-down

#             final_score = round(final_score, 2)

#             # Combine metadata
#             combined_metadata = {
#                 'llm_score': llm_score,
#                 'rule_score': rule_score,
#                 'llm_confidence': llm_confidence,
#                 **rule_metadata
#             }

#             # Enhanced justification
#             justification = f"{llm_justification}\n\nRule-based analysis: "
#             if combined_metadata.get('total_graceful', 0) > combined_metadata.get('total_negative', 0):
#                 justification += f"Found {combined_metadata['total_graceful']} graceful indicators vs {combined_metadata.get('total_negative', 0)} negative indicators. "
#             elif combined_metadata.get('total_negative', 0) > 0:
#                 justification += f"Found {combined_metadata.get('total_negative', 0)} negative indicators vs {combined_metadata.get('total_graceful', 0)} graceful indicators. "

#             # Highlight key patterns
#             if combined_metadata.get('team_deflection_count', 0) > 0:
#                 justification += f"Candidate deflects credit to team ({combined_metadata['team_deflection_count']} instance(s)). "
#             if combined_metadata.get('humble_perspective_count', 0) > 0:
#                 justification += f"Maintains humble perspective ({combined_metadata['humble_perspective_count']} instance(s)). "
#             if combined_metadata.get('credit_grabbing_count', 0) > 0:
#                 justification += f"WARNING: {combined_metadata['credit_grabbing_count']} credit-grabbing behavior(s) detected. "
#             if combined_metadata.get('false_modesty_count', 0) > 0:
#                 justification += f"WARNING: {combined_metadata['false_modesty_count']} instance(s) of false modesty. "
#             if combined_metadata.get('fishing_count', 0) > 0:
#                 justification += f"Note: {combined_metadata['fishing_count']} instance(s) of fishing for compliments. "

#             result = {
#                 'score': final_score,
#                 'confidence': llm_confidence,
#                 'justification': justification.strip(),
#                 'metadata': combined_metadata,
#                 'evidence': llm_result.get('evidence', [])
#             }

#             logger.info(f"PraiseHandling analysis complete: score={final_score}, "
#                        f"graceful={combined_metadata.get('total_graceful', 0)}, "
#                        f"negative={combined_metadata.get('total_negative', 0)}")

#             return result

#         except Exception as e:
#             logger.error(f"Error in PraiseHandling analysis: {str(e)}")
#             return {
#                 'score': 5.0,
#                 'confidence': 0.0,
#                 'justification': f"Analysis failed: {str(e)}",
#                 'metadata': {'error': str(e)},
#                 'evidence': []
#             }








"""
PraiseHandling Agent - Evaluates how gracefully the candidate handles compliments.

This agent assesses how the candidate responds to praise and recognition.
Combines LLM-based analysis with rule-based pattern matching for robust evaluation.

Scoring: 0-10 (higher score = more graceful/humble handling of praise = higher humility)
"""

import re
import logging
from typing import Dict, List, Tuple
from backend.core.agents.llm_agent import LLMAgent

logger = logging.getLogger(__name__)


class PraiseHandlingAgent(LLMAgent):
    """
    Agent to evaluate how gracefully the candidate handles compliments and praise.

    Positive indicators:
    - Deflects credit to team/others
    - Acknowledges context and support
    - Maintains humble perspective
    - Focuses on learning/growth from success
    - Recognizes luck or fortunate circumstances
    - Shares credit appropriately

    Negative indicators:
    - Eagerly accepts all credit
    - Inflates achievements when praised
    - Doesn't acknowledge team/others
    - False modesty ("I'm terrible, actually")
    - Fishing for more compliments
    """

    # Positive graceful handling patterns
    GRACEFUL_PATTERNS = {
        'team_deflection': [
            r'\b(?:it\s+was|was\s+really|mostly)\s+(?:the\s+)?(?:team|they|we|everyone|my\s+colleagues?)',
            r'\b(?:couldn\'t\s+have|wouldn\'t\s+have)\s+done\s+it\s+without\s+(?:the\s+team|them|their\s+help|everyone)',
            r'\b(?:team|they|we|everyone)\s+(?:deserves?|should\s+get)\s+(?:the\s+)?(?:credit|recognition|praise)',
            r'\bshare\s+(?:the\s+)?(?:credit|recognition)\s+with\s+(?:my\s+)?(?:team|colleagues?|everyone)',
            r'\b(?:lucky|fortunate)\s+to\s+(?:have|work\s+with)\s+(?:such\s+a\s+)?(?:great\s+)?(?:team|colleagues?)',
            r'\b(?:redirect|deflect)(?:ed|ing)?\s+(?:the\s+)?(?:credit|recognition|praise)\s+to',
            r'\b(?:felt|feels?)\s+(?:wrong|uncomfortable|awkward)\s+(?:accepting|taking)\s+(?:it|credit|recognition)\s+(?:alone|by myself)',
            r'\brepresents?\s+(?:the\s+)?(?:work|effort|contribution)\s+of\s+(?:everyone|the\s+team|\d+\s+people)',
            r'\b(?:really|truly|actually)\s+(?:the\s+)?(?:team\'s|everyone\'s)\s+(?:success|achievement|win)',
        ],
        'context_acknowledgment': [
            r'\b(?:had\s+)?(?:good|great|excellent|strong)\s+(?:support|help|guidance|mentorship)',
            r'\b(?:benefited|learned)\s+from\s+(?:working\s+with|my\s+)?(?:mentors?|colleagues?|team|experienced\s+people)',
            r'\b(?:right\s+)?(?:place|time|opportunity|circumstances?)',
            r'\b(?:favorable|supportive|helpful)\s+(?:conditions?|environment|circumstances?|context)',
            r'\bstood\s+on\s+the\s+shoulders\s+of',
        ],
        'humble_perspective': [
            r'\b(?:still|always)\s+(?:learning|improving|growing|have\s+more\s+to\s+learn)',
            r'\b(?:there\'s|so)\s+(?:much|still\s+a\s+lot)\s+(?:more\s+)?(?:to\s+)?(?:learn|improve|do|achieve)',
            r'\b(?:just|simply)\s+(?:did\s+)?(?:my\s+)?(?:job|part|what\s+was\s+needed)',
            r'\b(?:small|modest|humble)\s+(?:contribution|part|role)',
            r'\b(?:one\s+of|part\s+of)\s+(?:many|the\s+team)',
        ],
        'growth_focus': [
            r'\blearned\s+(?:a\s+lot|so\s+much)\s+from\s+(?:the|this|that)\s+(?:experience|project|challenge)',
            r'\b(?:helped\s+me|made\s+me)\s+(?:grow|learn|improve|better|stronger)',
            r'\bfocus(?:ed)?\s+on\s+(?:learning|growth|improvement|getting\s+better)',
            r'\b(?:next\s+time|moving\s+forward)\s+(?:I\'ll|I\s+can|I\s+want\s+to)\s+(?:do\s+)?(?:better|improve)',
        ],
        'appropriate_acceptance': [
            r'\bthank\s+you(?:\s+for\s+(?:saying|noticing|recognizing))?',
            r'\b(?:appreciate|grateful\s+for)\s+(?:the\s+)?(?:recognition|kind\s+words|feedback)',
            r'\b(?:proud|happy|pleased)\s+(?:of|with)\s+(?:what\s+)?(?:we|the\s+team)\s+(?:achieved|accomplished)',
            r'\bglad\s+(?:it|the\s+work)\s+(?:was\s+)?(?:helpful|valuable|useful)',
        ]
    }

    # Negative self-aggrandizing or false modesty patterns
    NEGATIVE_PATTERNS = {
        'credit_grabbing': [
            r'\b(?:yes|absolutely|definitely|exactly)(?:,)?\s+(?:I|my)\s+(?:did|was|made|achieved)',
            r'\b(?:I|my)\s+(?:single-handedly|alone|by\s+myself|independently)\s+(?:did|achieved|accomplished|built)',
            r'\bthat\'s\s+(?:right|correct|true)(?:,)?\s+(?:I|my)',
            r'\b(?:I\'m|I\s+am)\s+(?:the\s+)?(?:best|top|leading|premier)\s+(?:at|in)',
            r'\bonly\s+I\s+(?:could|can)\s+(?:have\s+)?(?:done|achieved)',
        ],
        'achievement_inflation': [
            r'\band\s+(?:actually|also|even)\s+(?:I|my)\s+(?:did|achieved|accomplished)\s+(?:more|better)',
            r'\bnot\s+just\s+(?:that|X)(?:,)?\s+(?:but\s+)?(?:I|my)\s+(?:also|even)',
            r'\bthat\'s\s+(?:nothing|just\s+the\s+start)(?:,)?\s+(?:I|my)\s+(?:also|even|actually)',
            r'\b(?:forgot|didn\'t\s+mention)\s+(?:I|my)\s+(?:also|even)',
        ],
        'false_modesty': [
            r'\b(?:I\'m|I\s+am)\s+(?:terrible|awful|horrible|not\s+good)\s+at\s+(?:this|it|everything)',
            r'\b(?:I|my)\s+(?:don\'t\s+deserve|not\s+worthy\s+of)\s+(?:this|the\s+praise|recognition)',
            r'\b(?:I|my)\s+(?:got\s+)?(?:lucky|was\s+just\s+lucky)(?:\s+is\s+all)?$',  # Pure luck, no skill
            r'\b(?:anyone|everybody)\s+could\s+(?:have\s+)?done\s+(?:it|this|that)$',  # Excessive self-deprecation
        ],
        'fishing': [
            r'\b(?:I|my)\s+(?:guess|suppose|think)\s+(?:I|my)\s+(?:did\s+)?(?:okay|alright|decent)',
            r'\b(?:was\s+it|did\s+I)\s+(?:really\s+)?(?:good|okay|alright)\?',
            r'\b(?:you\s+really\s+)?think\s+(?:so|that)\?',
            r'\btell\s+me\s+more\s+about\s+(?:what|how)\s+(?:you\s+)?(?:liked|thought)',
        ]
    }

    def __init__(
        self,
        agent_id: str = "praise_handling_agent",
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
            factors=[FactorName.PRAISE_HANDLING],
            llm_client=llm_client,
            config=merged_config
        )

        # Compile patterns for efficiency
        self.graceful_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.GRACEFUL_PATTERNS.items()
        }

        self.negative_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.NEGATIVE_PATTERNS.items()
        }

        logger.info("PraiseHandlingAgent initialized")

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
        for patterns in self.graceful_compiled.values():
            all_patterns.extend(patterns)
        for patterns in self.negative_compiled.values():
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

    def _extract_praise_contexts(self, text: str) -> List[str]:
        """Extract contexts where praise is mentioned."""
        contexts = []

        # Patterns for praise contexts
        context_patterns = [
            r'(?:when|after)\s+(?:I|we)\s+(?:received|got|heard)\s+(?:praise|recognition|compliment|award)',
            r'(?:told|said)\s+(?:I|we)\s+(?:did\s+)?(?:great|excellent|amazing|good)\s+(?:job|work)',
            r'(?:praised|complimented|recognized)\s+(?:me|us|my|our)\s+for',
            r'(?:award|recognition|accolade)\s+for',
        ]

        for pattern_str in context_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            matches = pattern.finditer(text)
            for match in matches:
                # Get surrounding context
                start = max(0, match.start() - 50)
                end = min(len(text), match.end() + 150)
                context = text[start:end].strip()
                if context and len(context) > 20:
                    contexts.append(context)
                    if len(contexts) >= 5:
                        return contexts

        return contexts

    def _calculate_rule_score(self, text: str) -> Tuple[float, Dict]:
        """Calculate score based on pattern matching rules."""

        # Count pattern matches
        graceful_counts = self._count_pattern_matches(text, self.graceful_compiled)
        negative_counts = self._count_pattern_matches(text, self.negative_compiled)

        # Calculate grace score (0-10) - IMPROVED for better differentiation
        grace_score = 5.0  # Start neutral

        # Add points for graceful behaviors - INCREASED multipliers
        team_deflection_count = graceful_counts.get('team_deflection', 0)
        context_count = graceful_counts.get('context_acknowledgment', 0)
        humble_count = graceful_counts.get('humble_perspective', 0)
        growth_count = graceful_counts.get('growth_focus', 0)
        appropriate_count = graceful_counts.get('appropriate_acceptance', 0)

        # INCREASED multipliers to reach 9+ for strong signals
        grace_score += min(team_deflection_count * 2.5, 4.5)  # Max +4.5 (was 3.0) - strongest signal
        grace_score += min(context_count * 1.5, 2.5)  # Max +2.5 (was 2.0)
        grace_score += min(humble_count * 2.0, 3.5)  # Max +3.5 (was 2.5)
        grace_score += min(growth_count * 1.5, 2.5)  # Max +2.5 (was 1.5)
        grace_score += min(appropriate_count * 1.0, 2.0)  # Max +2.0 (was 1.0)

        # BONUS: Multiple strong patterns = exceptional praise handling
        total_graceful = sum(graceful_counts.values())
        if total_graceful >= 5:
            grace_score += 1.5  # Bonus for 5+ graceful indicators
        elif total_graceful >= 3:
            grace_score += 0.8  # Bonus for 3-4 graceful indicators

        # Subtract points for negative behaviors
        credit_grabbing_count = negative_counts.get('credit_grabbing', 0)
        inflation_count = negative_counts.get('achievement_inflation', 0)
        false_modesty_count = negative_counts.get('false_modesty', 0)
        fishing_count = negative_counts.get('fishing', 0)

        grace_score -= min(credit_grabbing_count * 2.5, 4.0)  # Max -4
        grace_score -= min(inflation_count * 2.0, 3.0)  # Max -3
        grace_score -= min(false_modesty_count * 1.5, 3.0)  # Max -3
        grace_score -= min(fishing_count * 1.0, 2.0)  # Max -2

        # Clamp to 0-10
        grace_score = max(0.0, min(10.0, grace_score))

        # Build metadata
        metadata = {
            'graceful_patterns': graceful_counts,
            'negative_patterns': negative_counts,
            'team_deflection_count': team_deflection_count,
            'context_acknowledgment_count': context_count,
            'humble_perspective_count': humble_count,
            'growth_focus_count': growth_count,
            'appropriate_acceptance_count': appropriate_count,
            'credit_grabbing_count': credit_grabbing_count,
            'achievement_inflation_count': inflation_count,
            'false_modesty_count': false_modesty_count,
            'fishing_count': fishing_count,
            'total_graceful': sum(graceful_counts.values()),
            'total_negative': sum(negative_counts.values()),
        }

        metadata['grace_confidence'] = min(1.0, 0.6 + 0.05 * metadata['total_graceful'])

        # Extract praise contexts
        praise_contexts = self._extract_praise_contexts(text)
        if praise_contexts:
            metadata['praise_contexts'] = praise_contexts

        # Extract evidence spans using pattern matching
        evidence = self._extract_pattern_based_evidence(text)
        if evidence:
            metadata['evidence_spans'] = evidence

        return grace_score, metadata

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
                    factors_targeted=[FactorName.PRAISE_HANDLING]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript if transcript and transcript.strip() else "No response"
                )],
                factors_to_analyze=[FactorName.PRAISE_HANDLING]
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
        Analyze praise handling in the transcript.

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

            # Check if praise was actually mentioned
            if 4.8 <= llm_score <= 5.2:
                evidence_text = " ".join([str(e.get('text', '')) for e in llm_result.get('evidence', [])]).lower()
                praise_words = ["praise", "compli", "recogni", "thank", "award", "appreciat"]
                has_praise = any(word in evidence_text for word in praise_words)

                if has_praise:
                    logger.warning("⚠️ praise_handling: Praise found but scored neutral - forcing evaluation")
                    # Determine if handled well (shares credit) or poorly (takes all credit)
                    share_words = ["team", "we", "together", "others", "colleague"]
                    ego_words = ["i did", "my achievement", "i'm the best"]

                    if any(word in evidence_text for word in share_words):
                        llm_score = 7.0
                    elif any(word in evidence_text for word in ego_words):
                        llm_score = 3.0
                    else:
                        llm_score = 5.5

                    llm_confidence = 0.7

            force_rule_override = bool(
                llm_confidence <= 0.05 and
                (not llm_justification or 'failed' in llm_justification.lower())
            )

            # Get rule-based analysis
            rule_score, rule_metadata = self._calculate_rule_score(transcript)

            if force_rule_override:
                logger.debug("[praise_handling] LLM returned neutral/failed result – falling back to rule score")
                llm_score = rule_score
                llm_confidence = max(0.7, rule_metadata.get('grace_confidence', 0.7))
                llm_justification = 'Rule-based analysis used due to unavailable LLM signal.'

            # Weighted average: 50% LLM, 50% rules (increased rule weight for better pattern detection)
            final_score = (llm_score * 0.5) + (rule_score * 0.5)

            # CRITICAL: Preserve strong rule scores (lowered threshold from 7.5 to 7.0)
            if rule_score >= 7.0 and final_score < rule_score:
                logger.debug(
                    "[praise_handling] Preserving strong rule score %.2f over blended %.2f",
                    rule_score,
                    final_score,
                )
                final_score = rule_score
                llm_confidence = max(llm_confidence, 0.80)

            # Also preserve strong LLM scores when rules pull them down
            elif llm_score >= 8.5 and final_score < llm_score - 0.5:
                logger.debug(
                    "[praise_handling] Preserving excellent LLM score %.2f over blended %.2f (rule=%.2f)",
                    llm_score,
                    final_score,
                    rule_score
                )
                final_score = max(final_score, llm_score - 0.3)  # Allow small pull-down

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
            if combined_metadata.get('total_graceful', 0) > combined_metadata.get('total_negative', 0):
                justification += f"Found {combined_metadata['total_graceful']} graceful indicators vs {combined_metadata.get('total_negative', 0)} negative indicators. "
            elif combined_metadata.get('total_negative', 0) > 0:
                justification += f"Found {combined_metadata.get('total_negative', 0)} negative indicators vs {combined_metadata.get('total_graceful', 0)} graceful indicators. "

            # Highlight key patterns
            if combined_metadata.get('team_deflection_count', 0) > 0:
                justification += f"Candidate deflects credit to team ({combined_metadata['team_deflection_count']} instance(s)). "
            if combined_metadata.get('humble_perspective_count', 0) > 0:
                justification += f"Maintains humble perspective ({combined_metadata['humble_perspective_count']} instance(s)). "
            if combined_metadata.get('credit_grabbing_count', 0) > 0:
                justification += f"WARNING: {combined_metadata['credit_grabbing_count']} credit-grabbing behavior(s) detected. "
            if combined_metadata.get('false_modesty_count', 0) > 0:
                justification += f"WARNING: {combined_metadata['false_modesty_count']} instance(s) of false modesty. "
            if combined_metadata.get('fishing_count', 0) > 0:
                justification += f"Note: {combined_metadata['fishing_count']} instance(s) of fishing for compliments. "

            result = {
                'score': final_score,
                'confidence': llm_confidence,
                'justification': justification.strip(),
                'metadata': combined_metadata,
                'evidence': llm_result.get('evidence', [])
            }

            logger.info(f"PraiseHandling analysis complete: score={final_score}, "
                       f"graceful={combined_metadata.get('total_graceful', 0)}, "
                       f"negative={combined_metadata.get('total_negative', 0)}")

            return result

        except Exception as e:
            logger.error(f"Error in PraiseHandling analysis: {str(e)}")
            return {
                'score': 5.0,
                'confidence': 0.0,
                'justification': f"Analysis failed: {str(e)}",
                'metadata': {'error': str(e)},
                'evidence': []
            }