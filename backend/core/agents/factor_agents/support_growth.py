# """
# SupportGrowth Agent - Evaluates supporting others' development and growth.

# This agent assesses how the candidate helps others learn, grow, and succeed.
# Combines LLM-based analysis with rule-based pattern matching for robust evaluation.

# Scoring: 0-10 (higher score = more supportive of others' growth = higher humility)
# """

# import re
# import logging
# from typing import Dict, List, Tuple
# from backend.core.agents.llm_agent import LLMAgent

# logger = logging.getLogger(__name__)


# class SupportGrowthAgent(LLMAgent):
#     """
#     Agent to evaluate how the candidate supports others' development and growth.

#     Positive indicators:
#     - Mentoring and teaching others
#     - Enabling team members' success
#     - Sharing knowledge and resources
#     - Celebrating others' achievements
#     - Creating growth opportunities for others
#     - Investing time in others' development

#     Negative indicators:
#     - Only focused on own growth
#     - Hoarding knowledge or resources
#     - Competitive rather than collaborative
#     - Taking credit for others' development
#     - No mention of helping others
#     """

#     # Positive support patterns
#     SUPPORTIVE_PATTERNS = {
#         'mentoring': [
#             r'\b(?:mentored|coached|taught|trained|guided)\s+(?:a|my|our|the|new)?\s*(?:team|colleague|junior|new\s+hire|intern|member)',
#             r'\b(?:helped|supported|assisted)\s+(?:them|her|him|others?)\s+(?:learn|grow|develop|improve|succeed)',
#             r'\b(?:showed|explained|demonstrated)\s+(?:how\s+to|them|her|him)',
#             r'\bshared\s+(?:my\s+)?(?:knowledge|expertise|experience|skills?)\s+with',
#             r'\bspent\s+time\s+(?:helping|teaching|training|mentoring)',
#             r'\bI (?:regularly|weekly|monthly) (?:mentor|coach)\b',
#             r'\bset(?:ting)? up (?:learning|mentorship) (?:circles|programs)\b',
#             r'\bpaired\s+(?:junior|new) (?:engineers|designers|teammates) with mentors\b',
#             r'\b(?:office hours|open door) (?:for questions|for the team)\b',
#         ],
#         'enablement': [
#             r'\b(?:enabled|empowered|equipped)\s+(?:the\s+)?(?:team|them|others?|colleagues?)',
#             r'\b(?:gave|provided)\s+(?:them|her|him|others?)\s+(?:opportunities?|resources?|tools?|support)',
#             r'\b(?:created|built|established)\s+(?:a\s+)?(?:mentorship|learning|growth)\s+(?:program|culture|environment)',
#             r'\bremoved\s+(?:barriers|obstacles|blockers)\s+(?:for|so)\s+(?:them|the\s+team|others?)',
#             r'\b(?:invested\s+in|developed)\s+(?:their|others\')\s+(?:skills?|capabilities|growth)',
#             r'\b(?:set up|secured)\s+(?:training|conference|course) budgets?\b',
#             r'\b(?:built|launched)\s+(?:buddy|mentorship|apprenticeship) programs?\b',
#         ],
#         'knowledge_sharing': [
#             r'\b(?:shared|documented|published|wrote)\s+(?:a\s+)?(?:guide|tutorial|documentation|playbook|lessons?)',
#             r'\b(?:ran|led|organized)\s+(?:a\s+)?(?:workshop|training|session|presentation|demo)',
#             r'\b(?:created|started|initiated)\s+(?:a\s+)?(?:knowledge\s+base|wiki|learning\s+resource)',
#             r'\bpaired?\s+(?:with|them)\s+(?:to\s+)?(?:teach|share|explain)',
#             r'\bopen\s+(?:door|office|time)\s+(?:policy|for\s+questions)',
#             r'\bcurated\s+(?:learning|reading) lists? for the team\b',
#         ],
#         'recognition': [
#             r'\b(?:recognized|celebrated|highlighted|praised|acknowledged)\s+(?:their|her|his|the\s+team\'s)\s+(?:growth|achievement|success|progress|development)',
#             r'\b(?:proud|excited|happy)\s+(?:to\s+see|of)\s+(?:their|her|his|them)\s+(?:growth|success|development)',
#             r'\b(?:nominated|recommended)\s+(?:them|her|him)\s+for\s+(?:promotion|award|recognition)',
#             r'\b(?:advocated|spoke\s+up)\s+for\s+(?:their|her|his)\s+(?:advancement|promotion|development)',
#         ],
#         'opportunity_creation': [
#             r'\b(?:gave|offered|provided)\s+(?:them|her|him)\s+(?:the\s+)?(?:opportunity|chance)\s+to',
#             r'\b(?:delegated|assigned)\s+(?:challenging|stretch|growth)\s+(?:projects?|tasks?|assignments?)',
#             r'\b(?:introduced|connected)\s+(?:them|her|him)\s+to\s+(?:people|networks?|opportunities?)',
#             r'\b(?:sponsored|supported)\s+(?:their|her|his)\s+(?:conference|training|education|certification)',
#             r'\b(?:created|opened)\s+space for (?:them|the team) to lead\b',
#         ]
#     }

#     # Negative self-focused patterns
#     SELF_FOCUSED_PATTERNS = {
#         'only_self': [
#             r'\b(?:I|my)\s+(?:growth|development|learning|advancement|success)(?:\s+(?:was|is))?\s+(?:my\s+)?(?:priority|focus|goal)',
#             r'\b(?:focused|concentrated)\s+(?:only\s+)?on\s+(?:my\s+own|myself|my\s+career)',
#             r'\b(?:didn\'t\s+have\s+time|too\s+busy)\s+(?:to\s+)?(?:help|mentor|teach|support)\s+others?',
#             r'\b(?:never|rarely)\s+(?:mentored|helped|taught|supported)\s+(?:anyone|others?|colleagues?)',
#         ],
#         'competitive': [
#             r'\b(?:competed|competing)\s+(?:with|against)\s+(?:my\s+)?(?:peers|colleagues?|teammates?)',
#             r'\b(?:ahead\s+of|better\s+than)\s+(?:my\s+)?(?:peers|colleagues?|teammates?)',
#             r'\b(?:hoarded|kept|protected)\s+(?:my\s+)?(?:knowledge|expertise|secrets?|advantages?)',
#             r'\b(?:didn\'t\s+want|refused)\s+to\s+(?:share|teach|help|enable)\s+(?:others?|them)',
#         ],
#         'credit_taking': [
#             r'\b(?:I|my)\s+(?:taught|developed|grew|trained)\s+(?:them|the\s+team)(?:\s+and)?\s+(?:I|my)',
#             r'\btheir\s+success\s+(?:was|is)\s+(?:because\s+of|thanks\s+to|due\s+to)\s+me',
#             r'\b(?:took\s+credit|claimed)\s+for\s+(?:their|her|his)\s+(?:growth|development|success)',
#         ]
#     }

#     def __init__(
#         self,
#         agent_id: str = "support_growth_agent",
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
#             factors=[FactorName.SUPPORT_GROWTH],
#             llm_client=llm_client,
#             config=merged_config
#         )

#         # Compile patterns for efficiency
#         self.supportive_compiled = {
#             category: [re.compile(pattern, re.IGNORECASE)
#                       for pattern in patterns]
#             for category, patterns in self.SUPPORTIVE_PATTERNS.items()
#         }

#         self.self_focused_compiled = {
#             category: [re.compile(pattern, re.IGNORECASE)
#                       for pattern in patterns]
#             for category, patterns in self.SELF_FOCUSED_PATTERNS.items()
#         }

#         logger.info("SupportGrowthAgent initialized")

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
#         for patterns in self.supportive_compiled.values():
#             all_patterns.extend(patterns)
#         for patterns in self.self_focused_compiled.values():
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

#     def _detect_support_signals(self, transcript: str) -> Dict[str, any]:
#         """
#         CRITICAL: Detect explicit support/mentoring/helping signals BEFORE LLM.
#         This prevents the 0% accuracy issue by catching when NO support is mentioned.

#         Returns:
#             {
#                 'has_support': bool,
#                 'signal_count': int,
#                 'signals': List[str],
#                 'has_specific_people': bool,
#                 'has_outcomes': bool
#             }
#         """
#         transcript_lower = transcript.lower()

#         # Strong support signals (mentoring, coaching, helping)
#         strong_signals = [
#             "mentored", "coached", "taught", "trained", "helped develop",
#             "guided", "showed them", "walked them through", "helped learn",
#             "spent time with", "developed their", "built their skills",
#             "pair programmed with", "onboarded", "taught them how"
#         ]

#         # Moderate support signals (general helping)
#         moderate_signals = [
#             "helped", "supported", "assisted", "worked with them",
#             "showed", "explained", "shared knowledge", "demo'd",
#             "workshop", "training session", "created guide"
#         ]

#         # Weak signals (just teamwork, not necessarily support)
#         weak_signals = [
#             "team", "together", "collaborated", "worked on"
#         ]

#         detected_signals = []
#         signal_count = 0

#         # Count strong signals (weight: 2)
#         for signal in strong_signals:
#             if signal in transcript_lower:
#                 detected_signals.append(f"STRONG: '{signal}'")
#                 signal_count += 2

#         # Count moderate signals (weight: 1)
#         for signal in moderate_signals:
#             if signal in transcript_lower:
#                 detected_signals.append(f"MODERATE: '{signal}'")
#                 signal_count += 1

#         # Check for specific people mentioned (names, pronouns referring to mentees)
#         has_specific_people = bool(
#             re.search(r'\b(?:them|they|he|she|colleague|teammate|junior|new hire|intern)\b',
#                      transcript_lower) or
#             re.search(r'\b(?:mentored|coached|helped|taught)\s+[A-Z][a-z]+', transcript)
#         )

#         # Check for outcomes mentioned (they got promoted, learned X, now leading)
#         has_outcomes = bool(
#             re.search(r'\b(?:they|she|he)\s+(?:got promoted|learned|now|became|improved|grew)\b',
#                      transcript_lower) or
#             re.search(r'\b(?:promoted|successful|leading|confident|skilled)\b', transcript_lower)
#         )

#         return {
#             "has_support": signal_count > 0,
#             "signal_count": signal_count,
#             "signals": detected_signals,
#             "has_specific_people": has_specific_people,
#             "has_outcomes": has_outcomes
#         }

#     def _extract_mentoring_examples(self, text: str) -> List[str]:
#         """Extract specific mentoring/support examples mentioned."""
#         examples = []

#         # Patterns for mentoring examples
#         example_patterns = [
#             r'(?:mentored|coached|helped|taught)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',  # Names
#             r'(?:helped|supported)\s+(?:a|the)\s+([^.!?]{10,100}?)\s+(?:to|with|in)',
#             r'(?:taught|showed)\s+(?:them|her|him)\s+(?:how\s+to|about)\s+([^.!?]{10,80})',
#             r'(?:created|started)\s+(?:a\s+)?([^.!?]{10,80}?)\s+(?:program|initiative|workshop)',
#         ]

#         for pattern_str in example_patterns:
#             pattern = re.compile(pattern_str, re.IGNORECASE)
#             matches = pattern.finditer(text)
#             for match in matches:
#                 example = match.group(1).strip()
#                 if example and len(example) > 3:  # Meaningful examples
#                     examples.append(example)
#                     if len(examples) >= 8:  # Limit to 8 examples
#                         return examples

#         return examples

#     def _calculate_rule_score(self, text: str) -> Tuple[float, Dict]:
#         """Calculate score based on pattern matching rules."""

#         # Count pattern matches
#         supportive_counts = self._count_pattern_matches(text, self.supportive_compiled)
#         self_focused_counts = self._count_pattern_matches(text, self.self_focused_compiled)

#         # Calculate support score (0-10) - ADJUSTED for better high-score detection
#         support_score = 5.0  # Start neutral

#         # Add points for supportive behaviors (INCREASED multipliers)
#         mentoring_count = supportive_counts.get('mentoring', 0)
#         enablement_count = supportive_counts.get('enablement', 0)
#         knowledge_count = supportive_counts.get('knowledge_sharing', 0)
#         recognition_count = supportive_counts.get('recognition', 0)
#         opportunity_count = supportive_counts.get('opportunity_creation', 0)

#         # Increased multipliers to allow strong signals to reach 9-9.5
#         support_score += min(mentoring_count * 2.0, 4.5)  # Max +4.5 (was 3.0)
#         support_score += min(enablement_count * 1.8, 3.0)  # Max +3.0 (was 2.0)
#         support_score += min(knowledge_count * 1.5, 2.5)  # Max +2.5 (was 1.5)
#         support_score += min(recognition_count * 1.2, 2.0)  # Max +2.0 (was 1.5)
#         support_score += min(opportunity_count * 1.5, 2.5)  # Max +2.5 (was 2.0)

#         # Subtract points for self-focused behaviors
#         only_self_count = self_focused_counts.get('only_self', 0)
#         competitive_count = self_focused_counts.get('competitive', 0)
#         credit_taking_count = self_focused_counts.get('credit_taking', 0)

#         support_score -= min(only_self_count * 2.0, 4.0)  # Max -4
#         support_score -= min(competitive_count * 2.5, 4.0)  # Max -4
#         support_score -= min(credit_taking_count * 3.0, 4.0)  # Max -4 (very negative)

#         # Clamp to 0-10
#         support_score = max(0.0, min(10.0, support_score))

#         # Build metadata
#         metadata = {
#             'supportive_patterns': supportive_counts,
#             'self_focused_patterns': self_focused_counts,
#             'mentoring_count': mentoring_count,
#             'enablement_count': enablement_count,
#             'knowledge_sharing_count': knowledge_count,
#             'recognition_count': recognition_count,
#             'opportunity_creation_count': opportunity_count,
#             'only_self_count': only_self_count,
#             'competitive_count': competitive_count,
#             'credit_taking_count': credit_taking_count,
#             'total_supportive': sum(supportive_counts.values()),
#             'total_self_focused': sum(self_focused_counts.values()),
#         }

#         # Extract mentoring examples
#         mentoring_examples = self._extract_mentoring_examples(text)
#         if mentoring_examples:
#             metadata['mentoring_examples'] = mentoring_examples

#         # Extract evidence spans using pattern matching
#         evidence = self._extract_pattern_based_evidence(text)
#         if evidence:
#             metadata['evidence_spans'] = evidence

#         return support_score, metadata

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
#                     factors_targeted=[FactorName.SUPPORT_GROWTH]
#                 ),
#                 transcript=[TranscriptSegment(
#                     speaker="candidate",
#                     text=transcript if transcript and transcript.strip() else "No response"
#                 )],
#                 factors_to_analyze=[FactorName.SUPPORT_GROWTH]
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
#         Analyze support for others' growth in the transcript.

#         Args:
#             question: The interview question asked
#             transcript: The candidate's response transcript

#         Returns:
#             Dict with score, confidence, justification, and metadata
#         """
#         try:
#             # STEP 1: CRITICAL - Detect support signals FIRST
#             detection = self._detect_support_signals(transcript)

#             # STEP 2: If NO support signals detected, return neutral immediately
#             # This fixes the 0% accuracy issue
#             if not detection["has_support"]:
#                 logger.info(
#                     "[support_growth] NO support signals detected - returning neutral 5.0"
#                 )
#                 return {
#                     'score': 5.0,
#                     'confidence': 0.75,
#                     'justification': "No mentoring/helping/support signals detected in transcript. "
#                                    "Off-topic or focused on personal achievements only.",
#                     'metadata': {
#                         'detection': detection,
#                         'total_supportive': 0,
#                         'total_self_focused': 0
#                     },
#                     'evidence': []
#                 }

#             # STEP 3: Support signals found - proceed with LLM analysis
#             logger.info(
#                 f"[support_growth] Support signals detected: {detection['signal_count']} "
#                 f"signals={detection['signals']}"
#             )

#             # Get LLM analysis
#             llm_result = await self.analyze_with_llm(question, transcript)
#             llm_score = llm_result.get('score', 5.0)
#             llm_confidence = llm_result.get('confidence', 0.5)
#             llm_justification = llm_result.get('justification', '')

#             # Get rule-based analysis
#             rule_score, rule_metadata = self._calculate_rule_score(transcript)

#             # Weighted average with boosted LLM confidence: ~75% LLM, ~25% rules
#             # Boost LLM confidence by 1.5x to trust improved prompts more
#             boosted_llm_conf = min(1.0, llm_confidence * 1.5)
#             # Use fixed rule confidence for pattern matching
#             rule_confidence = 0.6
#             total_confidence = boosted_llm_conf + rule_confidence
#             llm_weight = boosted_llm_conf / total_confidence
#             rule_weight = rule_confidence / total_confidence

#             final_score = (llm_score * llm_weight) + (rule_score * rule_weight)

#             # Preserve strong rule scores (lowered threshold from 7.5 to 7.0)
#             if rule_score >= 7.0 and final_score < rule_score:
#                 logger.debug(
#                     "[support_growth] Preserving strong rule score %.2f over blended %.2f",
#                     rule_score,
#                     final_score,
#                 )
#                 final_score = rule_score
#                 llm_confidence = max(llm_confidence, 0.75)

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
#             if combined_metadata.get('total_supportive', 0) > combined_metadata.get('total_self_focused', 0):
#                 justification += f"Found {combined_metadata['total_supportive']} supportive indicators vs {combined_metadata.get('total_self_focused', 0)} self-focused indicators. "
#             elif combined_metadata.get('total_self_focused', 0) > 0:
#                 justification += f"Found {combined_metadata.get('total_self_focused', 0)} self-focused indicators vs {combined_metadata.get('total_supportive', 0)} supportive indicators. "

#             # Highlight key patterns
#             if combined_metadata.get('mentoring_count', 0) > 0:
#                 justification += f"Candidate shows {combined_metadata['mentoring_count']} mentoring instance(s). "
#             if combined_metadata.get('enablement_count', 0) > 0:
#                 justification += f"Actively enables others ({combined_metadata['enablement_count']} instance(s)). "
#             if combined_metadata.get('knowledge_sharing_count', 0) > 0:
#                 justification += f"Shares knowledge ({combined_metadata['knowledge_sharing_count']} instance(s)). "
#             if combined_metadata.get('competitive_count', 0) > 0:
#                 justification += f"WARNING: {combined_metadata['competitive_count']} competitive behavior(s) detected. "
#             if combined_metadata.get('credit_taking_count', 0) > 0:
#                 justification += f"WARNING: {combined_metadata['credit_taking_count']} instance(s) of taking credit for others' growth. "

#             result = {
#                 'score': final_score,
#                 'confidence': llm_confidence,
#                 'justification': justification.strip(),
#                 'metadata': combined_metadata,
#                 'evidence': llm_result.get('evidence', [])
#             }

#             logger.info(f"SupportGrowth analysis complete: score={final_score}, "
#                        f"supportive={combined_metadata.get('total_supportive', 0)}, "
#                        f"self_focused={combined_metadata.get('total_self_focused', 0)}")

#             return result

#         except Exception as e:
#             logger.error(f"Error in SupportGrowth analysis: {str(e)}")
#             return {
#                 'score': 5.0,
#                 'confidence': 0.0,
#                 'justification': f"Analysis failed: {str(e)}",
#                 'metadata': {'error': str(e)},
#                 'evidence': []
#             }











"""
SupportGrowth Agent - Evaluates supporting others' development and growth.

This agent assesses how the candidate helps others learn, grow, and succeed.
Combines LLM-based analysis with rule-based pattern matching for robust evaluation.

Scoring: 0-10 (higher score = more supportive of others' growth = higher humility)
"""

import re
import logging
from typing import Dict, List, Tuple
from backend.core.agents.llm_agent import LLMAgent

logger = logging.getLogger(__name__)


class SupportGrowthAgent(LLMAgent):
    """
    Agent to evaluate how the candidate supports others' development and growth.

    Positive indicators:
    - Mentoring and teaching others
    - Enabling team members' success
    - Sharing knowledge and resources
    - Celebrating others' achievements
    - Creating growth opportunities for others
    - Investing time in others' development

    Negative indicators:
    - Only focused on own growth
    - Hoarding knowledge or resources
    - Competitive rather than collaborative
    - Taking credit for others' development
    - No mention of helping others
    """

    # Positive support patterns
    SUPPORTIVE_PATTERNS = {
        'mentoring': [
            r'\b(?:mentored|coached|taught|trained|guided)\s+(?:a|my|our|the|new)?\s*(?:team|colleague|junior|new\s+hire|intern|member)',
            r'\b(?:helped|supported|assisted)\s+(?:them|her|him|others?)\s+(?:learn|grow|develop|improve|succeed)',
            r'\b(?:showed|explained|demonstrated)\s+(?:how\s+to|them|her|him)',
            r'\bshared\s+(?:my\s+)?(?:knowledge|expertise|experience|skills?)\s+with',
            r'\bspent\s+time\s+(?:helping|teaching|training|mentoring)',
            r'\bI (?:regularly|weekly|monthly) (?:mentor|coach)\b',
            r'\bset(?:ting)? up (?:learning|mentorship) (?:circles|programs)\b',
            r'\bpaired\s+(?:junior|new) (?:engineers|designers|teammates) with mentors\b',
            r'\b(?:office hours|open door) (?:for questions|for the team)\b',
        ],
        'enablement': [
            r'\b(?:enabled|empowered|equipped)\s+(?:the\s+)?(?:team|them|others?|colleagues?)',
            r'\b(?:gave|provided)\s+(?:them|her|him|others?)\s+(?:opportunities?|resources?|tools?|support)',
            r'\b(?:created|built|established)\s+(?:a\s+)?(?:mentorship|learning|growth)\s+(?:program|culture|environment)',
            r'\bremoved\s+(?:barriers|obstacles|blockers)\s+(?:for|so)\s+(?:them|the\s+team|others?)',
            r'\b(?:invested\s+in|developed)\s+(?:their|others\')\s+(?:skills?|capabilities|growth)',
            r'\b(?:set up|secured)\s+(?:training|conference|course) budgets?\b',
            r'\b(?:built|launched)\s+(?:buddy|mentorship|apprenticeship) programs?\b',
        ],
        'knowledge_sharing': [
            r'\b(?:shared|documented|published|wrote)\s+(?:a\s+)?(?:guide|tutorial|documentation|playbook|lessons?)',
            r'\b(?:ran|led|organized)\s+(?:a\s+)?(?:workshop|training|session|presentation|demo)',
            r'\b(?:created|started|initiated)\s+(?:a\s+)?(?:knowledge\s+base|wiki|learning\s+resource)',
            r'\bpaired?\s+(?:with|them)\s+(?:to\s+)?(?:teach|share|explain)',
            r'\bopen\s+(?:door|office|time)\s+(?:policy|for\s+questions)',
            r'\bcurated\s+(?:learning|reading) lists? for the team\b',
        ],
        'recognition': [
            r'\b(?:recognized|celebrated|highlighted|praised|acknowledged)\s+(?:their|her|his|the\s+team\'s)\s+(?:growth|achievement|success|progress|development)',
            r'\b(?:proud|excited|happy)\s+(?:to\s+see|of)\s+(?:their|her|his|them)\s+(?:growth|success|development)',
            r'\b(?:nominated|recommended)\s+(?:them|her|him)\s+for\s+(?:promotion|award|recognition)',
            r'\b(?:advocated|spoke\s+up)\s+for\s+(?:their|her|his)\s+(?:advancement|promotion|development)',
        ],
        'opportunity_creation': [
            r'\b(?:gave|offered|provided)\s+(?:them|her|him)\s+(?:the\s+)?(?:opportunity|chance)\s+to',
            r'\b(?:delegated|assigned)\s+(?:challenging|stretch|growth)\s+(?:projects?|tasks?|assignments?)',
            r'\b(?:introduced|connected)\s+(?:them|her|him)\s+to\s+(?:people|networks?|opportunities?)',
            r'\b(?:sponsored|supported)\s+(?:their|her|his)\s+(?:conference|training|education|certification)',
            r'\b(?:created|opened)\s+space for (?:them|the team) to lead\b',
        ]
    }

    # Negative self-focused patterns
    SELF_FOCUSED_PATTERNS = {
        'only_self': [
            r'\b(?:I|my)\s+(?:growth|development|learning|advancement|success)(?:\s+(?:was|is))?\s+(?:my\s+)?(?:priority|focus|goal)',
            r'\b(?:focused|concentrated)\s+(?:only\s+)?on\s+(?:my\s+own|myself|my\s+career)',
            r'\b(?:didn\'t\s+have\s+time|too\s+busy)\s+(?:to\s+)?(?:help|mentor|teach|support)\s+others?',
            r'\b(?:never|rarely)\s+(?:mentored|helped|taught|supported)\s+(?:anyone|others?|colleagues?)',
        ],
        'competitive': [
            r'\b(?:competed|competing)\s+(?:with|against)\s+(?:my\s+)?(?:peers|colleagues?|teammates?)',
            r'\b(?:ahead\s+of|better\s+than)\s+(?:my\s+)?(?:peers|colleagues?|teammates?)',
            r'\b(?:hoarded|kept|protected)\s+(?:my\s+)?(?:knowledge|expertise|secrets?|advantages?)',
            r'\b(?:didn\'t\s+want|refused)\s+to\s+(?:share|teach|help|enable)\s+(?:others?|them)',
        ],
        'credit_taking': [
            r'\b(?:I|my)\s+(?:taught|developed|grew|trained)\s+(?:them|the\s+team)(?:\s+and)?\s+(?:I|my)',
            r'\btheir\s+success\s+(?:was|is)\s+(?:because\s+of|thanks\s+to|due\s+to)\s+me',
            r'\b(?:took\s+credit|claimed)\s+for\s+(?:their|her|his)\s+(?:growth|development|success)',
        ]
    }

    def __init__(
        self,
        agent_id: str = "support_growth_agent",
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
            factors=[FactorName.SUPPORT_GROWTH],
            llm_client=llm_client,
            config=merged_config
        )

        # Compile patterns for efficiency
        self.supportive_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.SUPPORTIVE_PATTERNS.items()
        }

        self.self_focused_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.SELF_FOCUSED_PATTERNS.items()
        }

        logger.info("SupportGrowthAgent initialized")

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
        for patterns in self.supportive_compiled.values():
            all_patterns.extend(patterns)
        for patterns in self.self_focused_compiled.values():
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

    def _extract_mentoring_examples(self, text: str) -> List[str]:
        """Extract specific mentoring/support examples mentioned."""
        examples = []

        # Patterns for mentoring examples
        example_patterns = [
            r'(?:mentored|coached|helped|taught)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',  # Names
            r'(?:helped|supported)\s+(?:a|the)\s+([^.!?]{10,100}?)\s+(?:to|with|in)',
            r'(?:taught|showed)\s+(?:them|her|him)\s+(?:how\s+to|about)\s+([^.!?]{10,80})',
            r'(?:created|started)\s+(?:a\s+)?([^.!?]{10,80}?)\s+(?:program|initiative|workshop)',
        ]

        for pattern_str in example_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            matches = pattern.finditer(text)
            for match in matches:
                example = match.group(1).strip()
                if example and len(example) > 3:  # Meaningful examples
                    examples.append(example)
                    if len(examples) >= 8:  # Limit to 8 examples
                        return examples

        return examples

    def _calculate_rule_score(self, text: str) -> Tuple[float, Dict]:
        """Calculate score based on pattern matching rules."""

        # Count pattern matches
        supportive_counts = self._count_pattern_matches(text, self.supportive_compiled)
        self_focused_counts = self._count_pattern_matches(text, self.self_focused_compiled)

        # Calculate support score (0-10) - ADJUSTED for better high-score detection
        support_score = 5.0  # Start neutral

        # Add points for supportive behaviors (INCREASED multipliers)
        mentoring_count = supportive_counts.get('mentoring', 0)
        enablement_count = supportive_counts.get('enablement', 0)
        knowledge_count = supportive_counts.get('knowledge_sharing', 0)
        recognition_count = supportive_counts.get('recognition', 0)
        opportunity_count = supportive_counts.get('opportunity_creation', 0)

        # Increased multipliers to allow strong signals to reach 9-9.5
        support_score += min(mentoring_count * 2.0, 4.5)  # Max +4.5 (was 3.0)
        support_score += min(enablement_count * 1.8, 3.0)  # Max +3.0 (was 2.0)
        support_score += min(knowledge_count * 1.5, 2.5)  # Max +2.5 (was 1.5)
        support_score += min(recognition_count * 1.2, 2.0)  # Max +2.0 (was 1.5)
        support_score += min(opportunity_count * 1.5, 2.5)  # Max +2.5 (was 2.0)

        # Subtract points for self-focused behaviors
        only_self_count = self_focused_counts.get('only_self', 0)
        competitive_count = self_focused_counts.get('competitive', 0)
        credit_taking_count = self_focused_counts.get('credit_taking', 0)

        support_score -= min(only_self_count * 2.0, 4.0)  # Max -4
        support_score -= min(competitive_count * 2.5, 4.0)  # Max -4
        support_score -= min(credit_taking_count * 3.0, 4.0)  # Max -4 (very negative)

        # Clamp to 0-10
        support_score = max(0.0, min(10.0, support_score))

        # Build metadata
        metadata = {
            'supportive_patterns': supportive_counts,
            'self_focused_patterns': self_focused_counts,
            'mentoring_count': mentoring_count,
            'enablement_count': enablement_count,
            'knowledge_sharing_count': knowledge_count,
            'recognition_count': recognition_count,
            'opportunity_creation_count': opportunity_count,
            'only_self_count': only_self_count,
            'competitive_count': competitive_count,
            'credit_taking_count': credit_taking_count,
            'total_supportive': sum(supportive_counts.values()),
            'total_self_focused': sum(self_focused_counts.values()),
        }

        # Extract mentoring examples
        mentoring_examples = self._extract_mentoring_examples(text)
        if mentoring_examples:
            metadata['mentoring_examples'] = mentoring_examples

        # Extract evidence spans using pattern matching
        evidence = self._extract_pattern_based_evidence(text)
        if evidence:
            metadata['evidence_spans'] = evidence

        return support_score, metadata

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
                    factors_targeted=[FactorName.SUPPORT_GROWTH]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript if transcript and transcript.strip() else "No response"
                )],
                factors_to_analyze=[FactorName.SUPPORT_GROWTH]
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
        Analyze support for others' growth in the transcript.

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

            # CRITICAL: Validate LLM didn't default to 5.0
            if 4.8 <= llm_score <= 5.2:
                logger.warning(f"⚠️ support_growth: LLM returned neutral {llm_score}, forcing re-evaluation")
                # If evidence suggests helping, boost score
                evidence_text = " ".join([str(e.get('text', '')) for e in llm_result.get('evidence', [])]).lower()
                helping_words = ["mentor", "teach", "help", "train", "coach", "support", "guide"]
                if any(word in evidence_text for word in helping_words):
                    logger.info("Found helping evidence, adjusting score up from neutral")
                    llm_score = 6.5
                    llm_confidence = 0.75

            # Get rule-based analysis
            rule_score, rule_metadata = self._calculate_rule_score(transcript)

            # Weighted average with boosted LLM confidence: ~75% LLM, ~25% rules
            # Boost LLM confidence by 1.5x to trust improved prompts more
            boosted_llm_conf = min(1.0, llm_confidence * 1.5)
            # Use fixed rule confidence for pattern matching
            rule_confidence = 0.6
            total_confidence = boosted_llm_conf + rule_confidence
            llm_weight = boosted_llm_conf / total_confidence
            rule_weight = rule_confidence / total_confidence

            final_score = (llm_score * llm_weight) + (rule_score * rule_weight)

            # Preserve strong rule scores (lowered threshold from 7.5 to 7.0)
            if rule_score >= 7.0 and final_score < rule_score:
                logger.debug(
                    "[support_growth] Preserving strong rule score %.2f over blended %.2f",
                    rule_score,
                    final_score,
                )
                final_score = rule_score
                llm_confidence = max(llm_confidence, 0.75)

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
            if combined_metadata.get('total_supportive', 0) > combined_metadata.get('total_self_focused', 0):
                justification += f"Found {combined_metadata['total_supportive']} supportive indicators vs {combined_metadata.get('total_self_focused', 0)} self-focused indicators. "
            elif combined_metadata.get('total_self_focused', 0) > 0:
                justification += f"Found {combined_metadata.get('total_self_focused', 0)} self-focused indicators vs {combined_metadata.get('total_supportive', 0)} supportive indicators. "

            # Highlight key patterns
            if combined_metadata.get('mentoring_count', 0) > 0:
                justification += f"Candidate shows {combined_metadata['mentoring_count']} mentoring instance(s). "
            if combined_metadata.get('enablement_count', 0) > 0:
                justification += f"Actively enables others ({combined_metadata['enablement_count']} instance(s)). "
            if combined_metadata.get('knowledge_sharing_count', 0) > 0:
                justification += f"Shares knowledge ({combined_metadata['knowledge_sharing_count']} instance(s)). "
            if combined_metadata.get('competitive_count', 0) > 0:
                justification += f"WARNING: {combined_metadata['competitive_count']} competitive behavior(s) detected. "
            if combined_metadata.get('credit_taking_count', 0) > 0:
                justification += f"WARNING: {combined_metadata['credit_taking_count']} instance(s) of taking credit for others' growth. "

            result = {
                'score': final_score,
                'confidence': llm_confidence,
                'justification': justification.strip(),
                'metadata': combined_metadata,
                'evidence': llm_result.get('evidence', [])
            }

            logger.info(f"SupportGrowth analysis complete: score={final_score}, "
                       f"supportive={combined_metadata.get('total_supportive', 0)}, "
                       f"self_focused={combined_metadata.get('total_self_focused', 0)}")

            return result

        except Exception as e:
            logger.error(f"Error in SupportGrowth analysis: {str(e)}")
            return {
                'score': 5.0,
                'confidence': 0.0,
                'justification': f"Analysis failed: {str(e)}",
                'metadata': {'error': str(e)},
                'evidence': []
            }