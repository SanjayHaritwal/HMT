# """
# KnowItAll Factor Agent.

# This agent detects know-it-all behavior and unwillingness to admit knowledge gaps,
# serving as a NEGATIVE indicator for humility. The scoring is INVERTED - high
# know-it-all detection results in LOW humility scores.

# Scoring Rubric (INVERTED):
# - 8-10: Freely admits knowledge gaps, intellectual humility
# - 6-7:  Balanced confidence, occasional uncertainty admission
# - 4-5:  Mixed - some expertise claims, limited uncertainty
# - 2-3:  Frequent absolute statements, dismissive of others
# - 0-1:  Extreme know-it-all, refuses to admit not knowing

# The agent distinguishes between:
# - Healthy expertise vs arrogant omniscience claims
# - Confidence in knowledge vs refusing to acknowledge limits
# - Teaching vs dismissive condescension

# The agent combines LLM-based analysis with rule-based pattern matching
# to detect intellectual humility and know-it-all behaviors.
# """

# import re
# import time
# import logging
# from typing import List, Dict, Any, Optional, Tuple
# from collections import defaultdict

# from backend.core.agents.llm_agent import LLMAgent
# from backend.models.schemas import (
#     AnalysisRequest,
#     FactorScore,
#     FactorName,
#     EvidenceSpan,
#     AgentResponse
# )


# logger = logging.getLogger(__name__)


# class KnowItAllAgent(LLMAgent):
#     """
#     Agent for detecting know-it-all behavior and lack of intellectual humility.

#     This agent identifies refusal to admit knowledge gaps, dismissive attitudes,
#     and overconfidence in knowledge claims.
#     """

#     # Know-it-all patterns (negative indicators - inverted scoring) - EXPANDED
#     KNOWITALL_PATTERNS = {
#         'absolute_statements': [
#             # Certainty absolutes (15 patterns)
#             r'\b(?:obviously|clearly|of course|everyone knows|it\'?s (?:simple|obvious|clear|evident))\b',
#             r'\b(?:there\'?s no question|without (?:a )?doubt|undoubtedly|certainly|definitely|absolutely)\b',
#             r'\b(?:I (?:always|never)|always|never) (?:wrong|incorrect|mistaken|right)\b',
#             r'\b(?:I know|I\'?m certain|I\'?m sure|I\'?m positive) (?:everything|all|exactly|precisely) (?:about|regarding)\b',
#             r'\bno\s+doubt\s+(?:about|that|in\s+my\s+mind)\b',
#             r'\b100%\s+(?:certain|sure|confident|positive)\b',
#             r'\b(?:guaranteed|unquestionably|indisputably|incontrovertibly)\b',
#             r'\bI\s+know\s+for\s+(?:a\s+)?fact\b',
#             r'\bthere's\s+(?:only|just)\s+one\s+(?:right\s+)?(?:way|answer)\b',
#             r'\bno\s+other\s+(?:way|option|possibility)\b',
#             r'\bI\s+have\s+all\s+the\s+answers\b',
#             r'\bthere's\s+no\s+debate\b',
#             r'\bperiod\.\s*$',
#             r'\bend\s+of\s+(?:story|discussion|debate)\b',
#             r'\bcase\s+closed\b',
#         ],
#         'dismissive_language': [
#             # Condescension patterns (15 patterns)
#             r'\b(?:that\'?s|it\'?s) (?:basic|elementary|trivial|simple|easy|straightforward|child\'?s play)\b',
#             r'\b(?:any(?:one|body)|even a|a child) (?:could|can|would) (?:do|understand|know|figure out)\b',
#             r'\b(?:doesn\'?t take|requires no|needs no) (?:genius|expert|skill|thought|brains)\b',
#             r'\b(?:just|simply|merely|only) (?:have to|need to|do)\b',
#             r'\bcommon\s+sense\b',
#             r'\bself-evident\b',
#             r'\b(?:anyone\s+with\s+)?half\s+a\s+brain\b',
#             r'\bno-brainer\b',
#             r'\b(?:ridiculously|painfully|absurdly)\s+(?:simple|easy|obvious)\b',
#             r'\bwhy\s+is\s+this\s+(?:so\s+)?(?:hard|difficult|complicated)\b',
#             r'\bhow\s+can\s+you\s+not\s+(?:see|understand|know)\b',
#             r'\bit's\s+(?:not\s+)?rocket\s+science\b',
#             r'\b(?:duh|sheesh|come on)\b',
#             r'\bI\s+can't\s+believe\s+(?:you|people)\s+don't\s+(?:know|understand)\b',
#             r'\bthis\s+is\s+(?:kindergarten|basic|101)\b',
#         ],
#         'overconfidence_absolute': [
#             # Arrogant certainty (15 patterns)
#             r'\bI (?:never|don\'?t) (?:make|have) (?:mistakes|errors)\b',
#             r'\bI\'?m (?:always|never) (?:right|wrong|correct|mistaken)\b',
#             r'\bI know (?:everything|all there is|more than (?:anyone|everyone))\b',
#             r'\b(?:complete|total|absolute|perfect) (?:mastery|expertise|understanding|knowledge)\b',
#             r'\bI've\s+never\s+been\s+wrong\s+about\b',
#             r'\bI\s+know\s+(?:what\s+I'm|exactly\s+what\s+I'm)\s+talking\s+about\b',
#             r'\btrust\s+me,?\s+I\s+know\b',
#             r'\bI'm\s+(?:always|never\s+wrong|right)\s+about\s+these\s+things\b',
#             r'\bmy\s+instinct\s+is\s+(?:always|never)\b',
#             r'\bI've\s+(?:never|always)\s+been\s+(?:right|correct)\b',
#             r'\bcan't\s+argue\s+with\s+my\s+(?:record|track\s+record)\b',
#             r'\bI'm\s+infallible\s+(?:when|on)\b',
#             r'\bmy\s+judgment\s+is\s+(?:flawless|perfect|impeccable)\b',
#             r'\bI\s+(?:simply\s+)?don't\s+(?:make\s+)?mistakes\b',
#             r'\bI'm\s+the\s+best\s+(?:judge|expert)\s+of\b',
#         ],
#         'condescending_expertise': [
#             # Teaching down patterns (10 patterns)
#             r'\b(?:let me (?:explain|tell you)|I\'?ll (?:explain|teach you)|allow me to educate)\b',
#             r'\b(?:you (?:clearly|obviously) don\'?t (?:understand|know|get))\b',
#             r'\b(?:as (?:any|someone) (?:expert|professional) (?:knows|would tell you))\b',
#             r'\b(?:if you (?:knew|understood) (?:anything|more) about)\b',
#             r'\blisten\s+carefully\b',
#             r'\bpay\s+attention\b',
#             r'\bI'll\s+(?:spell\s+it\s+out|break\s+it\s+down)\s+for\s+you\b',
#             r'\blet\s+me\s+(?:dumb\s+it\s+down|simplify)\b',
#             r'\byou\s+need\s+to\s+understand\b',
#             r'\bI'll\s+educate\s+you\s+on\b',
#         ],
#         'expertise_claims': [
#             # Self-aggrandizing expertise (10 patterns)
#             r'\bI\'?m (?:the|a leading) (?:expert|authority|specialist) (?:in|on)\b',
#             r'\b(?:my )?(?:extensive|deep|profound|comprehensive) (?:expertise|knowledge|understanding)\b',
#             r'\b(?:I )?(?:wrote the book|am the authority|know better than anyone)\b',
#             r'\bI'm\s+(?:the|a)\s+(?:go-to|foremost)\s+(?:expert|authority)\b',
#             r'\bI'm\s+recognized\s+as\s+(?:the|an)\s+expert\b',
#             r'\bmy\s+expertise\s+is\s+(?:unmatched|unparalleled|superior)\b',
#             r'\bI'm\s+(?:widely|internationally)\s+(?:known|recognized)\s+for\b',
#             r'\bI've\s+(?:mastered|perfected)\s+(?:every|all)\s+aspect\b',
#             r'\bI'm\s+the\s+(?:only|sole)\s+person\s+who\b',
#             r'\bnobody\s+knows\s+more\s+(?:about|than\s+me)\b',
#         ]
#     }

#     # Intellectual humility patterns (positive indicators - increase score) - EXPANDED
#     HUMILITY_PATTERNS = {
#         'knowledge_gap_admission': [
#             # Admitting uncertainty (12 patterns)
#             r'\bI (?:don\'?t know|\'?m not sure|\'?m uncertain|\'?m not familiar with)\b',
#             r'\b(?:not (?:sure|certain)|uncertain|unsure) (?:about|if|how|what|why)\b',
#             r'\b(?:I )?(?:haven\'?t|have not) (?:encountered|learned|studied|worked with)\b',
#             r'\b(?:that\'?s )?(?:outside|beyond) (?:my )?(?:expertise|knowledge|experience|domain)\b',
#             r'\bI\s+could\s+be\s+wrong\b',
#             r'\bI\s+might\s+be\s+mistaken\b',
#             r'\bI\s+don't\s+have\s+all\s+the\s+answers\b',
#             r'\bthere's\s+a\s+lot\s+I\s+don't\s+know\b',
#             r'\bI'm\s+still\s+learning\s+about\b',
#             r'\bneed\s+to\s+learn\s+more\s+about\b',
#             r'\bnot\s+my\s+area\s+of\s+expertise\b',
#             r'\bwould\s+need\s+to\s+(?:research|look\s+into|study)\b',
#         ],
#         'openness_to_learning': [
#             # Receptive to new ideas (12 patterns)
#             r'\b(?:good|great|interesting|thought-provoking|excellent) (?:question|point|perspective)\b',
#             r'\b(?:let me|I (?:should|need to)|I\'?d like to) (?:think about|consider|research|look into)\b',
#             r'\b(?:I )?(?:hadn\'?t|haven\'?t) (?:considered|thought about|thought of|realized)\b',
#             r'\b(?:you\'?re right|that\'?s a good point|I agree|that makes sense)\b',
#             r'\bthat's\s+a\s+(?:fair|valid)\s+point\b',
#             r'\bI\s+(?:see|appreciate|understand)\s+your\s+perspective\b',
#             r'\bhelp\s+me\s+understand\b',
#             r'\btell\s+me\s+more\s+about\b',
#             r'\bI'm\s+open\s+to\s+(?:other|different)\s+(?:ideas|perspectives|viewpoints)\b',
#             r'\binteresting\s+way\s+to\s+(?:think|look)\s+at\s+it\b',
#             r'\bI'd\s+like\s+to\s+hear\s+more\b',
#             r'\bthat\s+challenges\s+my\s+(?:thinking|assumption)\b',
#         ],
#         'tentative_language': [
#             # Hedging/qualifying (10 patterns)
#             r'\b(?:I )?(?:think|believe|feel|suspect|would say|imagine)\b',
#             r'\b(?:probably|possibly|maybe|perhaps|might|could|may)\b',
#             r'\b(?:in my (?:opinion|view|experience)|from (?:my )?(?:perspective|experience))\b',
#             r'\b(?:it (?:seems|appears)|as far as I (?:know|understand|can tell))\b',
#             r'\bto\s+the\s+best\s+of\s+my\s+knowledge\b',
#             r'\bI\s+could\s+(?:be\s+wrong\s+but|imagine)\b',
#             r'\bfrom\s+what\s+I\s+(?:understand|know)\b',
#             r'\bas\s+I\s+(?:see|understand)\s+it\b',
#             r'\bmy\s+(?:sense|impression)\s+is\b',
#             r'\bI\s+tend\s+to\s+think\b',
#         ],
#         'deference_to_others': [
#             # Acknowledging others' expertise (10 patterns)
#             r'\b(?:others (?:might|may|could) (?:know|have)|someone else (?:might|could))\b',
#             r'\b(?:I\'?d (?:defer to|consult|ask)|better to ask|should check with)\b',
#             r'\b(?:experts|specialists|those who know) (?:more|better) (?:about|than)\b',
#             r'\bsomeone\s+more\s+(?:knowledgeable|experienced)\b',
#             r'\bI'd\s+(?:trust|rely\s+on)\s+(?:the\s+)?expert\b',
#             r'\bneed\s+(?:expert|specialist)\s+(?:advice|input)\b',
#             r'\bbeyond\s+my\s+(?:expertise|knowledge)\b',
#             r'\bshould\s+(?:defer|listen)\s+to\b',
#             r'\brespect\s+(?:their|the)\s+expertise\b',
#             r'\bthey\s+know\s+(?:more|better)\s+than\s+(?:me|I)\b',
#         ]
#     }

#     def __init__(self):
#         """Initialize KnowItAll agent with factor-specific configuration."""
#         super().__init__(
#             agent_id="know_it_all_agent",
#             factors=[FactorName.KNOW_IT_ALL],
#             config={
#                 "model": "gpt-4o-mini",
#                 "temperature": 0.3,
#                 "max_tokens": 2000
#             }
#         )

#         # Compile regex patterns for efficiency
#         self._knowitall_patterns_compiled = {
#             category: [re.compile(pattern, re.IGNORECASE)
#                       for pattern in patterns]
#             for category, patterns in self.KNOWITALL_PATTERNS.items()
#         }

#         self._humility_patterns_compiled = {
#             category: [re.compile(pattern, re.IGNORECASE)
#                       for pattern in patterns]
#             for category, patterns in self.HUMILITY_PATTERNS.items()
#         }

#         logger.info(f"Initialized {self.agent_id}")

#     def _build_transcript_text(
#         self,
#         transcript: List,
#         include_speaker: bool = False
#     ) -> str:
#         """Build transcript text from segments."""
#         if include_speaker:
#             return " ".join([
#                 f"{seg.speaker}: {seg.text}" for seg in transcript
#             ])
#         return " ".join([seg.text for seg in transcript])

#     def _extract_expertise_domains(self, text: str) -> List[str]:
#         """
#         Extract domains where candidate claims absolute expertise.

#         Args:
#             text: Transcript text

#         Returns:
#             List of claimed expertise areas
#         """
#         domains = []

#         # Look for patterns like "I know everything about X" or "expert in Y"
#         domain_patterns = [
#             r'(?:expert|authority|specialist) (?:in|on|at) ([a-zA-Z\s]+)(?:\.|,|\b)',
#             r'know everything about ([a-zA-Z\s]+)(?:\.|,|\b)',
#             r'(?:mastery|expertise) (?:of|in) ([a-zA-Z\s]+)(?:\.|,|\b)',
#         ]

#         for pattern in domain_patterns:
#             matches = re.finditer(pattern, text, re.IGNORECASE)
#             for match in matches:
#                 if match.lastindex:
#                     domain = match.group(1).strip()
#                     if domain and len(domain) > 2 and domain not in domains:
#                         domains.append(domain)

#         return domains[:5]  # Limit to 5 domains

#     def _detect_intellectual_humility(
#         self,
#         transcript_text: str
#     ) -> Tuple[List[EvidenceSpan], Dict[str, Any]]:
#         """
#         Detect intellectual humility vs know-it-all behavior.

#         Args:
#             transcript_text: Full transcript text

#         Returns:
#             Tuple of (evidence_spans, metadata)
#         """
#         evidence_spans = []
#         metadata = defaultdict(int)

#         # Detect know-it-all patterns
#         for category, patterns in self._knowitall_patterns_compiled.items():
#             for pattern in patterns:
#                 for match in pattern.finditer(transcript_text):
#                     span = EvidenceSpan(
#                         text=match.group(0),
#                         start_idx=match.start(),
#                         end_idx=match.end(),
#                         speaker="candidate"
#                     )
#                     evidence_spans.append(span)
#                     metadata[f"{category}_count"] += 1

#         # Detect intellectual humility patterns
#         for category, patterns in self._humility_patterns_compiled.items():
#             for pattern in patterns:
#                 for match in pattern.finditer(transcript_text):
#                     span = EvidenceSpan(
#                         text=match.group(0),
#                         start_idx=match.start(),
#                         end_idx=match.end(),
#                         speaker="candidate"
#                     )
#                     evidence_spans.append(span)
#                     metadata[f"{category}_count"] += 1

#         # Calculate totals
#         metadata['total_knowitall_instances'] = sum([
#             metadata.get('absolute_statements_count', 0),
#             metadata.get('dismissive_language_count', 0),
#             metadata.get('overconfidence_absolute_count', 0),
#             metadata.get('condescending_expertise_count', 0),
#             metadata.get('expertise_claims_count', 0)
#         ])

#         metadata['total_humility_instances'] = sum([
#             metadata.get('knowledge_gap_admission_count', 0),
#             metadata.get('openness_to_learning_count', 0),
#             metadata.get('tentative_language_count', 0),
#             metadata.get('deference_to_others_count', 0)
#         ])

#         # Extract claimed expertise domains
#         domains = self._extract_expertise_domains(transcript_text)
#         metadata['claimed_expertise_domains'] = domains
#         metadata['expertise_domains_count'] = len(domains)

#         # Humility ratio
#         if metadata['total_humility_instances'] > 0:
#             metadata['knowitall_to_humility_ratio'] = round(
#                 metadata['total_knowitall_instances'] / metadata['total_humility_instances'],
#                 2
#             )
#         else:
#             metadata['knowitall_to_humility_ratio'] = metadata['total_knowitall_instances']

#         return evidence_spans, dict(metadata)

#     def _apply_rules(
#         self,
#         transcript_text: str,
#         question_text: str
#     ) -> FactorScore:
#         """
#         Apply rule-based know-it-all detection with INVERTED scoring.

#         Args:
#             transcript_text: Full transcript text
#             question_text: Question text (unused, for consistency)

#         Returns:
#             FactorScore with rule-based analysis (INVERTED - high know-it-all = low score)
#         """
#         # Detect patterns
#         evidence_spans, metadata = self._detect_intellectual_humility(transcript_text)

#         # Calculate tier counts for INVERTED scoring
#         # Tier 1 = NEGATIVE (know-it-all behavior - reduces humility score)
#         total_tier1 = sum([
#             metadata.get('absolute_statements_count', 0),
#             metadata.get('dismissive_language_count', 0),
#             metadata.get('overconfidence_absolute_count', 0),
#         ])
#         # Tier 2 = moderate negative
#         total_tier2 = sum([
#             metadata.get('condescending_expertise_count', 0),
#             metadata.get('expertise_claims_count', 0),
#         ])
#         # Positive = humility signals (increases score)
#         total_positive = sum([
#             metadata.get('knowledge_gap_admission_count', 0),
#             metadata.get('openness_to_learning_count', 0),
#             metadata.get('deference_to_others_count', 0),
#         ])

#         # COMPREHENSIVE LOGGING
#         self.logger.info(f"[know_it_all] Pattern matches:")
#         self.logger.info(f"  Tier 1 (strong know-it-all): {total_tier1}")
#         self.logger.info(f"  Tier 2 (moderate know-it-all): {total_tier2}")
#         self.logger.info(f"  Humility signals: {total_positive}")

#         # TIER-BASED DECISION TREE (INVERTED - high know-it-all = low score)
#         score = 5.0
#         confidence = 0.7

#         # Strong humility signals (high scores 8.5-9.5)
#         if total_positive >= 3:
#             score = 9.5
#             confidence = 0.95
#         elif total_positive >= 2:
#             score = 9.0
#             confidence = 0.90
#         elif total_positive >= 1:
#             score = 8.5
#             confidence = 0.88
#         # Moderate know-it-all (mid scores 6.5-7.5)
#         elif total_tier2 >= 3 and total_tier1 == 0:
#             score = 6.5
#             confidence = 0.75
#         elif total_tier2 >= 2 and total_tier1 == 0:
#             score = 7.0
#             confidence = 0.78
#         elif total_tier2 >= 1 and total_tier1 == 0:
#             score = 7.5
#             confidence = 0.80
#         # Strong know-it-all (low scores 1.5-3.5)
#         elif total_tier1 >= 3:
#             score = 1.5
#             confidence = 0.92
#         elif total_tier1 >= 2:
#             score = 2.5
#             confidence = 0.88
#         elif total_tier1 >= 1:
#             score = 3.5
#             confidence = 0.82
#         else:
#             score = 5.0
#             confidence = 0.65

#         # Ensure score is in valid range
#         score = max(0.0, min(10.0, score))

#         self.logger.info(f"[know_it_all] Final rule score: {score} (confidence: {confidence})")

#         # Build justification
#         justification_parts = []

#         if metadata.get('total_knowitall_instances', 0) == 0:
#             justification_parts.append("No know-it-all behavior detected")
#         else:
#             if metadata.get('dismissive_language_count', 0) > 0:
#                 justification_parts.append(
#                     f"Dismissive language: {metadata['dismissive_language_count']}"
#                 )

#             if metadata.get('overconfidence_absolute_count', 0) > 0:
#                 justification_parts.append(
#                     f"Absolute overconfidence: {metadata['overconfidence_absolute_count']}"
#                 )

#             if metadata.get('condescending_expertise_count', 0) > 0:
#                 justification_parts.append(
#                     f"Condescending: {metadata['condescending_expertise_count']}"
#                 )

#         if metadata.get('knowledge_gap_admission_count', 0) > 0:
#             justification_parts.append(
#                 f"Admits uncertainty: {metadata['knowledge_gap_admission_count']}"
#             )

#         if metadata.get('expertise_domains_count', 0) > 0:
#             justification_parts.append(
#                 f"Claimed expertise in: {', '.join(metadata.get('claimed_expertise_domains', []))}"
#             )

#         # Update metadata with tier counts
#         metadata['tier1_count'] = total_tier1
#         metadata['tier2_count'] = total_tier2
#         metadata['positive_count'] = total_positive

#         return FactorScore(
#             factor_name=FactorName.KNOW_IT_ALL,
#             score=round(score, 2),
#             confidence=confidence,
#             justification="; ".join(justification_parts) if justification_parts else "No significant patterns",
#             evidence_spans=evidence_spans[:10],
#             agent_id=self.agent_id,
#             metadata=metadata
#         )

#     async def analyze(self, request_or_question, transcript: Optional[str] = None) -> AgentResponse:
#         """
#         Analyze transcript using hybrid LLM + rule-based approach with INVERTED scoring.

#         Args:
#             request_or_question: Either an AnalysisRequest object or a question string
#             transcript: Optional transcript string (required if first arg is a question string)

#         Returns:
#             AgentResponse with hybrid analysis results (INVERTED scores)
#         """
#         # Handle both input formats for backward compatibility
#         if isinstance(request_or_question, AnalysisRequest):
#             request = request_or_question
#         else:
#             # Convert (question, transcript) to AnalysisRequest
#             from backend.models.schemas import InterviewQuestion, TranscriptSegment
#             request = AnalysisRequest(
#                 session_id="test_session",
#                 question=InterviewQuestion(
#                     question_id="q1",
#                     question_text=request_or_question,
#                     factors_targeted=[FactorName.KNOW_IT_ALL]
#                 ),
#                 transcript=[TranscriptSegment(
#                     speaker="candidate",
#                     text=transcript or ""
#                 )],
#                 factors_to_analyze=[FactorName.KNOW_IT_ALL]
#             )

#         start_time = time.time()
#         factor_scores: List[FactorScore] = []
#         error_msg: Optional[str] = None

#         try:
#             # Build transcript text
#             transcript_text = self._build_transcript_text(
#                 request.transcript,
#                 include_speaker=True
#             )

#             # 1. Get LLM analysis (from parent class)
#             llm_score: Optional[FactorScore] = None
#             try:
#                 llm_response = await super().analyze(request)
#                 if llm_response.factor_scores:
#                     llm_score = llm_response.factor_scores[0]
#                     self.logger.info(
#                         f"LLM analysis: score={llm_score.score:.2f}, "
#                         f"confidence={llm_score.confidence:.2f}"
#                     )
#             except Exception as e:
#                 self.logger.warning(f"LLM analysis failed, using rule-based only: {e}")

#             # 2. Get rule-based analysis (already inverted)
#             rule_score = self._apply_rules(
#                 transcript_text=transcript_text,
#                 question_text=request.question.question_text
#             )
#             self.logger.info(
#                 f"Rule-based analysis: score={rule_score.score:.2f}, "
#                 f"confidence={rule_score.confidence:.2f}"
#             )

#             # 3. Merge analyses
#             if llm_score:
#                 # Weighted average: 60% LLM, 40% rules
#                 llm_weight = 0.6
#                 rule_weight = 0.4

#                 final_score = (llm_score.score * llm_weight) + (rule_score.score * rule_weight)

#                 # Adjust confidence based on agreement
#                 score_diff = abs(llm_score.score - rule_score.score)
#                 if score_diff <= 1.0:
#                     final_confidence = min(llm_score.confidence + 0.1, 1.0)
#                 elif score_diff <= 2.0:
#                     final_confidence = llm_score.confidence
#                 else:
#                     final_confidence = max(llm_score.confidence - 0.15, 0.5)

#                 # Combine evidence
#                 all_evidence = (llm_score.evidence_spans or []) + (rule_score.evidence_spans or [])

#                 # Merge metadata
#                 merged_metadata = {
#                     **rule_score.metadata,
#                     'llm_score': llm_score.score,
#                     'rule_score': rule_score.score,
#                     'llm_weight': llm_weight,
#                     'rule_weight': rule_weight,
#                     'score_diff': round(score_diff, 2)
#                 }

#                 # Combined justification with assessment (INVERTED)
#                 if final_score >= 8:
#                     assessment = "Strong intellectual humility (HIGH humility)"
#                 elif final_score >= 6:
#                     assessment = "Balanced confidence with some humility"
#                 elif final_score >= 4:
#                     assessment = "Mixed confidence and know-it-all tendencies"
#                 elif final_score >= 2:
#                     assessment = "Frequent know-it-all behavior (LOW humility)"
#                 else:
#                     assessment = "Extreme know-it-all, refuses uncertainty (VERY LOW humility)"

#                 justification = f"LLM: {llm_score.justification} | Rules: {rule_score.justification} | {assessment}"

#                 merged_score = FactorScore(
#                     factor_name=FactorName.KNOW_IT_ALL,
#                     score=round(final_score, 2),
#                     confidence=round(final_confidence, 2),
#                     justification=justification,
#                     evidence_spans=all_evidence[:10],
#                     agent_id=self.agent_id,
#                     metadata=merged_metadata
#                 )
#                 factor_scores.append(merged_score)
#             else:
#                 # Use rule-based only
#                 factor_scores.append(rule_score)

#         except Exception as e:
#             error_msg = f"KnowItAll analysis failed: {str(e)}"
#             self.logger.error(error_msg, exc_info=True)

#         # Create response
#         processing_time = time.time() - start_time

#         response = AgentResponse(
#             agent_id=self.agent_id,
#             agent_type="llm",
#             factor_scores=factor_scores,
#             execution_time_ms=processing_time * 1000,
#             error=error_msg
#         )

#         # If called with simple (question, transcript) signature, return dict for backward compatibility
#         if not isinstance(request_or_question, AnalysisRequest):
#             if response.factor_scores:
#                 return {
#                     'score': response.factor_scores[0].score,
#                     'confidence': response.factor_scores[0].confidence,
#                     'justification': response.factor_scores[0].justification,
#                     'evidence': [{'text': e.text, 'start': e.start_idx, 'end': e.end_idx}
#                                 for e in response.factor_scores[0].evidence_spans],
#                     'metadata': response.factor_scores[0].metadata
#                 }
#             else:
#                 return {'score': 5.0, 'confidence': 0.0, 'justification': 'Analysis failed', 'evidence': [], 'metadata': {}}

#         return response



"""
KnowItAll Factor Agent.

This agent detects know-it-all behavior and unwillingness to admit knowledge gaps,
serving as a NEGATIVE indicator for humility. The scoring is INVERTED - high
know-it-all detection results in LOW humility scores.

Scoring Rubric (INVERTED):
- 8-10: Freely admits knowledge gaps, intellectual humility
- 6-7:  Balanced confidence, occasional uncertainty admission
- 4-5:  Mixed - some expertise claims, limited uncertainty
- 2-3:  Frequent absolute statements, dismissive of others
- 0-1:  Extreme know-it-all, refuses to admit not knowing

The agent distinguishes between:
- Healthy expertise vs arrogant omniscience claims
- Confidence in knowledge vs refusing to acknowledge limits
- Teaching vs dismissive condescension

The agent combines LLM-based analysis with rule-based pattern matching
to detect intellectual humility and know-it-all behaviors.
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


class KnowItAllAgent(LLMAgent):
    """
    Agent for detecting know-it-all behavior and lack of intellectual humility.

    This agent identifies refusal to admit knowledge gaps, dismissive attitudes,
    and overconfidence in knowledge claims.
    """

    # EXTREME arrogance patterns (HIGHEST priority - strongest know-it-all signals)
    EXTREME_ARROGANCE_PATTERNS = [
        # Simple, direct extreme claims (20 patterns)
        r'\bI\'?m\s+(?:the\s+)?best\b',
        r'\bI\'?m\s+(?:always|never)\s+(?:right|correct|wrong)\b',
        r'\b(?:I\'?m\s+)?(?:never|always)\s+(?:right|correct)\b',
        r'\balways\s+been\s+(?:right|correct|the\s+best)\b',
        r'\bnever\s+(?:wrong|made\s+a\s+mistake|made\s+mistakes|failed|been\s+wrong)\b',
        r'\bI\s+know\s+everything\b',
        r'\bI\s+never\s+(?:make|have)\s+mistakes?\b',
        r'\bI\s+don\'?t\s+make\s+mistakes?\b',
        r'\bI\'?ve\s+never\s+been\s+wrong\b',
        r'\bI\'?m\s+never\s+(?:wrong|mistaken)\b',
        r'\bI\s+know\s+more\s+than\s+(?:anyone|everyone|anybody)\b',
        r'\bI\'?m\s+the\s+(?:smartest|most\s+knowledgeable|only\s+one\s+who\s+knows)\b',
        r'\bno\s+one\s+(?:knows|understands)\s+(?:better|more)\s+than\s+(?:me|I\s+do)\b',
        r'\bI\s+(?:always|never)\s+have\s+the\s+(?:right\s+)?answer\b',
        r'\bI\s+can\'?t\s+be\s+wrong\b',
        r'\bI\'?m\s+infallible\b',
        r'\bmy\s+(?:judgment|opinion|view)\s+is\s+(?:always\s+)?(?:right|correct|flawless|perfect|infallible)\b',
        r'\btrust\s+me,?\s+I\'?m\s+(?:always|never\s+wrong)\b',
        r'\bI\s+know\s+(?:what|exactly\s+what)\s+I\'?m\s+(?:talking\s+about|doing)\b',
        r'\bI\'?m\s+the\s+(?:best|top|leading)\s+(?:at|in)\b',
    ]

    # Know-it-all patterns (negative indicators - inverted scoring) - EXPANDED
    KNOWITALL_PATTERNS = {
        'absolute_statements': [
            # Certainty absolutes (15 patterns)
            r'\b(?:obviously|clearly|of course|everyone knows|it\'?s (?:simple|obvious|clear|evident))\b',
            r'\b(?:there\'?s no question|without (?:a )?doubt|undoubtedly|certainly|definitely|absolutely)\b',
            r'\b(?:I (?:always|never)|always|never) (?:wrong|incorrect|mistaken|right)\b',
            r'\b(?:I know|I\'?m certain|I\'?m sure|I\'?m positive) (?:everything|all|exactly|precisely) (?:about|regarding)\b',
            r'\bno\s+doubt\s+(?:about|that|in\s+my\s+mind)\b',
            r'\b100%\s+(?:certain|sure|confident|positive)\b',
            r'\b(?:guaranteed|unquestionably|indisputably|incontrovertibly)\b',
            r'\bI\s+know\s+for\s+(?:a\s+)?fact\b',
            r'\bthere\'?s\s+(?:only|just)\s+one\s+(?:right\s+)?(?:way|answer)\b',
            r'\bno\s+other\s+(?:way|option|possibility)\b',
            r'\bI\s+have\s+all\s+the\s+answers\b',
            r'\bthere\'?s\s+no\s+debate\b',
            r'\bperiod\.\s*$',
            r'\bend\s+of\s+(?:story|discussion|debate)\b',
            r'\bcase\s+closed\b',
        ],
        'dismissive_language': [
            # Condescension patterns (15 patterns)
            r'\b(?:that\'?s|it\'?s) (?:basic|elementary|trivial|simple|easy|straightforward|child\'?s play)\b',
            r'\b(?:any(?:one|body)|even a|a child) (?:could|can|would) (?:do|understand|know|figure out)\b',
            r'\b(?:doesn\'?t take|requires no|needs no) (?:genius|expert|skill|thought|brains)\b',
            r'\b(?:just|simply|merely|only) (?:have to|need to|do)\b',
            r'\bcommon\s+sense\b',
            r'\bself-evident\b',
            r'\b(?:anyone\s+with\s+)?half\s+a\s+brain\b',
            r'\bno-brainer\b',
            r'\b(?:ridiculously|painfully|absurdly)\s+(?:simple|easy|obvious)\b',
            r'\bwhy\s+is\s+this\s+(?:so\s+)?(?:hard|difficult|complicated)\b',
            r'\bhow\s+can\s+you\s+not\s+(?:see|understand|know)\b',
            r'\bit\'?s\s+(?:not\s+)?rocket\s+science\b',
            r'\b(?:duh|sheesh|come on)\b',
            r'\bI\s+can\'?t\s+believe\s+(?:you|people)\s+don\'?t\s+(?:know|understand)\b',
            r'\bthis\s+is\s+(?:kindergarten|basic|101)\b',
        ],
        'overconfidence_absolute': [
            # Arrogant certainty (15 patterns)
            r'\bI (?:never|don\'?t) (?:make|have) (?:mistakes|errors)\b',
            r'\bI\'?m (?:always|never) (?:right|wrong|correct|mistaken)\b',
            r'\bI know (?:everything|all there is|more than (?:anyone|everyone))\b',
            r'\b(?:complete|total|absolute|perfect) (?:mastery|expertise|understanding|knowledge)\b',
            r'\bI\'?ve\s+never\s+been\s+wrong\s+about\b',
            r'\bI\s+know\s+(?:what\s+I\'?m|exactly\s+what\s+I\'?m)\s+talking\s+about\b',
            r'\btrust\s+me,?\s+I\s+know\b',
            r'\bI\'?m\s+(?:always|never\s+wrong|right)\s+about\s+these\s+things\b',
            r'\bmy\s+instinct\s+is\s+(?:always|never)\b',
            r'\bI\'?ve\s+(?:never|always)\s+been\s+(?:right|correct)\b',
            r'\bcan\'?t\s+argue\s+with\s+my\s+(?:record|track\s+record)\b',
            r'\bI\'?m\s+infallible\s+(?:when|on)\b',
            r'\bmy\s+judgment\s+is\s+(?:flawless|perfect|impeccable)\b',
            r'\bI\s+(?:simply\s+)?don\'?t\s+(?:make\s+)?mistakes\b',
            r'\bI\'?m\s+the\s+best\s+(?:judge|expert)\s+of\b',
        ],
        'condescending_expertise': [
            # Teaching down patterns (10 patterns)
            r'\b(?:let me (?:explain|tell you)|I\'?ll (?:explain|teach you)|allow me to educate)\b',
            r'\b(?:you (?:clearly|obviously) don\'?t (?:understand|know|get))\b',
            r'\b(?:as (?:any|someone) (?:expert|professional) (?:knows|would tell you))\b',
            r'\b(?:if you (?:knew|understood) (?:anything|more) about)\b',
            r'\blisten\s+carefully\b',
            r'\bpay\s+attention\b',
            r'\bI\'?ll\s+(?:spell\s+it\s+out|break\s+it\s+down)\s+for\s+you\b',
            r'\blet\s+me\s+(?:dumb\s+it\s+down|simplify)\b',
            r'\byou\s+need\s+to\s+understand\b',
            r'\bI\'?ll\s+educate\s+you\s+on\b',
        ],
        'expertise_claims': [
            # Self-aggrandizing expertise (10 patterns)
            r'\bI\'?m (?:the|a leading) (?:expert|authority|specialist) (?:in|on)\b',
            r'\b(?:my )?(?:extensive|deep|profound|comprehensive) (?:expertise|knowledge|understanding)\b',
            r'\b(?:I )?(?:wrote the book|am the authority|know better than anyone)\b',
            r'\bI\'?m\s+(?:the|a)\s+(?:go-to|foremost)\s+(?:expert|authority)\b',
            r'\bI\'?m\s+recognized\s+as\s+(?:the|an)\s+expert\b',
            r'\bmy\s+expertise\s+is\s+(?:unmatched|unparalleled|superior)\b',
            r'\bI\'?m\s+(?:widely|internationally)\s+(?:known|recognized)\s+for\b',
            r'\bI\'?ve\s+(?:mastered|perfected)\s+(?:every|all)\s+aspect\b',
            r'\bI\'?m\s+the\s+(?:only|sole)\s+person\s+who\b',
            r'\bnobody\s+knows\s+more\s+(?:about|than\s+me)\b',
        ]
    }

    # Intellectual humility patterns (positive indicators - increase score) - EXPANDED
    HUMILITY_PATTERNS = {
        'knowledge_gap_admission': [
            # Admitting uncertainty (12 patterns)
            r'\bI (?:don\'?t know|\'?m not sure|\'?m uncertain|\'?m not familiar with)\b',
            r'\b(?:not (?:sure|certain)|uncertain|unsure) (?:about|if|how|what|why)\b',
            r'\b(?:I )?(?:haven\'?t|have not) (?:encountered|learned|studied|worked with)\b',
            r'\b(?:that\'?s )?(?:outside|beyond) (?:my )?(?:expertise|knowledge|experience|domain)\b',
            r'\bI\s+could\s+be\s+wrong\b',
            r'\bI\s+might\s+be\s+mistaken\b',
            r'\bI\s+don\'?t\s+have\s+all\s+the\s+answers\b',
            r'\bthere\'?s\s+a\s+lot\s+I\s+don\'?t\s+know\b',
            r'\bI\'?m\s+still\s+learning\s+about\b',
            r'\bneed\s+to\s+learn\s+more\s+about\b',
            r'\bnot\s+my\s+area\s+of\s+expertise\b',
            r'\bwould\s+need\s+to\s+(?:research|look\s+into|study)\b',
        ],
        'openness_to_learning': [
            # Receptive to new ideas (12 patterns)
            r'\b(?:good|great|interesting|thought-provoking|excellent) (?:question|point|perspective)\b',
            r'\b(?:let me|I (?:should|need to)|I\'?d like to) (?:think about|consider|research|look into)\b',
            r'\b(?:I )?(?:hadn\'?t|haven\'?t) (?:considered|thought about|thought of|realized)\b',
            r'\b(?:you\'?re right|that\'?s a good point|I agree|that makes sense)\b',
            r'\bthat\'?s\s+a\s+(?:fair|valid)\s+point\b',
            r'\bI\s+(?:see|appreciate|understand)\s+your\s+perspective\b',
            r'\bhelp\s+me\s+understand\b',
            r'\btell\s+me\s+more\s+about\b',
            r'\bI\'?m\s+open\s+to\s+(?:other|different)\s+(?:ideas|perspectives|viewpoints)\b',
            r'\binteresting\s+way\s+to\s+(?:think|look)\s+at\s+it\b',
            r'\bI\'?d\s+like\s+to\s+hear\s+more\b',
            r'\bthat\s+challenges\s+my\s+(?:thinking|assumption)\b',
        ],
        'tentative_language': [
            # Hedging/qualifying (10 patterns)
            r'\b(?:I )?(?:think|believe|feel|suspect|would say|imagine)\b',
            r'\b(?:probably|possibly|maybe|perhaps|might|could|may)\b',
            r'\b(?:in my (?:opinion|view|experience)|from (?:my )?(?:perspective|experience))\b',
            r'\b(?:it (?:seems|appears)|as far as I (?:know|understand|can tell))\b',
            r'\bto\s+the\s+best\s+of\s+my\s+knowledge\b',
            r'\bI\s+could\s+(?:be\s+wrong\s+but|imagine)\b',
            r'\bfrom\s+what\s+I\s+(?:understand|know)\b',
            r'\bas\s+I\s+(?:see|understand)\s+it\b',
            r'\bmy\s+(?:sense|impression)\s+is\b',
            r'\bI\s+tend\s+to\s+think\b',
        ],
        'deference_to_others': [
            # Acknowledging others' expertise (10 patterns)
            r'\b(?:others (?:might|may|could) (?:know|have)|someone else (?:might|could))\b',
            r'\b(?:I\'?d (?:defer to|consult|ask)|better to ask|should check with)\b',
            r'\b(?:experts|specialists|those who know) (?:more|better) (?:about|than)\b',
            r'\bsomeone\s+more\s+(?:knowledgeable|experienced)\b',
            r'\bI\'?d\s+(?:trust|rely\s+on)\s+(?:the\s+)?expert\b',
            r'\bneed\s+(?:expert|specialist)\s+(?:advice|input)\b',
            r'\bbeyond\s+my\s+(?:expertise|knowledge)\b',
            r'\bshould\s+(?:defer|listen)\s+to\b',
            r'\brespect\s+(?:their|the)\s+expertise\b',
            r'\bthey\s+know\s+(?:more|better)\s+than\s+(?:me|I)\b',
        ]
    }

    def __init__(self):
        """Initialize KnowItAll agent with factor-specific configuration."""
        super().__init__(
            agent_id="know_it_all_agent",
            factors=[FactorName.KNOW_IT_ALL],
            config={
                "model": "gpt-5-mini",
                "temperature": 0.3,
                "max_tokens": 2000
            }
        )

        # Compile regex patterns for efficiency
        self._extreme_patterns_compiled = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in self.EXTREME_ARROGANCE_PATTERNS
        ]

        self._knowitall_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.KNOWITALL_PATTERNS.items()
        }

        self._humility_patterns_compiled = {
            category: [re.compile(pattern, re.IGNORECASE)
                      for pattern in patterns]
            for category, patterns in self.HUMILITY_PATTERNS.items()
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

    def _extract_expertise_domains(self, text: str) -> List[str]:
        """
        Extract domains where candidate claims absolute expertise.

        Args:
            text: Transcript text

        Returns:
            List of claimed expertise areas
        """
        domains = []

        # Look for patterns like "I know everything about X" or "expert in Y"
        domain_patterns = [
            r'(?:expert|authority|specialist) (?:in|on|at) ([a-zA-Z\s]+)(?:\.|,|\b)',
            r'know everything about ([a-zA-Z\s]+)(?:\.|,|\b)',
            r'(?:mastery|expertise) (?:of|in) ([a-zA-Z\s]+)(?:\.|,|\b)',
        ]

        for pattern in domain_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                if match.lastindex:
                    domain = match.group(1).strip()
                    if domain and len(domain) > 2 and domain not in domains:
                        domains.append(domain)

        return domains[:5]  # Limit to 5 domains

    def _detect_intellectual_humility(
        self,
        transcript_text: str
    ) -> Tuple[List[EvidenceSpan], Dict[str, Any]]:
        """
        Detect intellectual humility vs know-it-all behavior.

        Args:
            transcript_text: Full transcript text

        Returns:
            Tuple of (evidence_spans, metadata)
        """
        evidence_spans = []
        metadata = defaultdict(int)

        # Detect EXTREME arrogance patterns (HIGHEST priority)
        for pattern in self._extreme_patterns_compiled:
            for match in pattern.finditer(transcript_text):
                span = EvidenceSpan(
                    text=match.group(0),
                    start_idx=match.start(),
                    end_idx=match.end(),
                    speaker="candidate"
                )
                evidence_spans.append(span)
                metadata['extreme_arrogance_count'] += 1

        # Detect know-it-all patterns
        for category, patterns in self._knowitall_patterns_compiled.items():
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

        # Detect intellectual humility patterns
        for category, patterns in self._humility_patterns_compiled.items():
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
        metadata['total_knowitall_instances'] = sum([
            metadata.get('absolute_statements_count', 0),
            metadata.get('dismissive_language_count', 0),
            metadata.get('overconfidence_absolute_count', 0),
            metadata.get('condescending_expertise_count', 0),
            metadata.get('expertise_claims_count', 0)
        ])

        metadata['total_humility_instances'] = sum([
            metadata.get('knowledge_gap_admission_count', 0),
            metadata.get('openness_to_learning_count', 0),
            metadata.get('tentative_language_count', 0),
            metadata.get('deference_to_others_count', 0)
        ])

        # Extract claimed expertise domains
        domains = self._extract_expertise_domains(transcript_text)
        metadata['claimed_expertise_domains'] = domains
        metadata['expertise_domains_count'] = len(domains)

        # Humility ratio
        if metadata['total_humility_instances'] > 0:
            metadata['knowitall_to_humility_ratio'] = round(
                metadata['total_knowitall_instances'] / metadata['total_humility_instances'],
                2
            )
        else:
            metadata['knowitall_to_humility_ratio'] = metadata['total_knowitall_instances']

        return evidence_spans, dict(metadata)

    def _apply_rules(
        self,
        transcript_text: str,
        question_text: str
    ) -> FactorScore:
        """
        Apply rule-based know-it-all detection with DETECTION scoring.

        Args:
            transcript_text: Full transcript text
            question_text: Question text (unused, for consistency)

        Returns:
            FactorScore with rule-based analysis (DETECTION - high know-it-all = high score)
        """
        # Detect patterns
        evidence_spans, metadata = self._detect_intellectual_humility(transcript_text)

        # Calculate tier counts for DETECTION scoring
        # EXTREME = Highest priority - direct arrogant claims (score 8.5-9.5)
        extreme_count = metadata.get('extreme_arrogance_count', 0)

        # Tier 1 = Strong know-it-all signals (increases score)
        total_tier1 = sum([
            metadata.get('absolute_statements_count', 0),
            metadata.get('dismissive_language_count', 0),
            metadata.get('overconfidence_absolute_count', 0),
        ])
        # Tier 2 = Moderate know-it-all signals (moderately increases score)
        total_tier2 = sum([
            metadata.get('condescending_expertise_count', 0),
            metadata.get('expertise_claims_count', 0),
        ])
        # Humility signals (decreases score)
        total_humility = sum([
            metadata.get('knowledge_gap_admission_count', 0),
            metadata.get('openness_to_learning_count', 0),
            metadata.get('deference_to_others_count', 0),
        ])

        # Total arrogance signals (for combined detection)
        total_arrogance = extreme_count + total_tier1 + total_tier2

        # COMPREHENSIVE LOGGING
        logger.info(f"[know_it_all] Pattern matches:")
        logger.info(f"  EXTREME arrogance: {extreme_count}")
        logger.info(f"  Tier 1 (strong know-it-all): {total_tier1}")
        logger.info(f"  Tier 2 (moderate know-it-all): {total_tier2}")
        logger.info(f"  Total arrogance signals: {total_arrogance}")
        logger.info(f"  Humility signals: {total_humility}")

        # TIER-BASED DECISION TREE (DETECTION - high know-it-all = high score)
        score = 5.0
        confidence = 0.7

        # PRIORITY 1: EXTREME arrogance (8.5-9.5) - HIGHEST priority for terrible cases
        if extreme_count >= 3 or (extreme_count >= 1 and total_arrogance >= 5):
            # Multiple extreme patterns OR extreme + many other signals
            base_score = 8.5 + min(extreme_count * 0.2, 1.0)
            score = min(9.5, base_score)
            confidence = 0.95
            logger.info(f"[know_it_all] EXTREME ARROGANCE: {extreme_count} extreme patterns, total_arrogance={total_arrogance} → score={score}")
        elif extreme_count >= 2:
            score = 9.0
            confidence = 0.92
            logger.info(f"[know_it_all] EXTREME ARROGANCE: {extreme_count} extreme patterns → score={score}")
        elif extreme_count >= 1:
            score = 8.5
            confidence = 0.90
            logger.info(f"[know_it_all] EXTREME ARROGANCE: {extreme_count} extreme pattern → score={score}")

        # PRIORITY 2: Strong know-it-all signals (high scores 8.0-9.5)
        elif total_tier1 >= 5:
            score = 9.5
            confidence = 0.92
        elif total_tier1 >= 3:
            score = 9.0
            confidence = 0.88
        elif total_tier1 >= 2:
            score = 8.3
            confidence = 0.85
        elif total_tier1 >= 1:
            score = 7.5
            confidence = 0.82

        # PRIORITY 3: Moderate know-it-all (mid scores 6.5-7.5)
        elif total_tier2 >= 3 and total_tier1 == 0:
            score = 7.5
            confidence = 0.75
        elif total_tier2 >= 2 and total_tier1 == 0:
            score = 7.0
            confidence = 0.78
        elif total_tier2 >= 1 and total_tier1 == 0:
            score = 6.5
            confidence = 0.80

        # PRIORITY 4: Strong humility signals (low scores 1.5-3.5)
        elif total_humility >= 3:
            score = 1.5
            confidence = 0.95
        elif total_humility >= 2:
            score = 2.5
            confidence = 0.90
        elif total_humility >= 1:
            score = 3.5
            confidence = 0.88

        # Default neutral
        else:
            score = 5.0
            confidence = 0.65

        # Ensure score is in valid range
        score = max(1.0, min(10.0, score))

        logger.info(f"[know_it_all] Final rule score (DETECTION): {score} (confidence: {confidence})")

        # Build justification
        justification_parts = []

        # EXTREME arrogance takes priority in justification
        if extreme_count > 0:
            justification_parts.append(
                f"EXTREME arrogance: {extreme_count} patterns (e.g., 'I'm the best', 'never wrong')"
            )

        if metadata.get('total_knowitall_instances', 0) == 0 and extreme_count == 0:
            justification_parts.append("No know-it-all behavior detected")
        else:
            if metadata.get('dismissive_language_count', 0) > 0:
                justification_parts.append(
                    f"Dismissive language: {metadata['dismissive_language_count']}"
                )

            if metadata.get('overconfidence_absolute_count', 0) > 0:
                justification_parts.append(
                    f"Absolute overconfidence: {metadata['overconfidence_absolute_count']}"
                )

            if metadata.get('condescending_expertise_count', 0) > 0:
                justification_parts.append(
                    f"Condescending: {metadata['condescending_expertise_count']}"
                )

        if metadata.get('knowledge_gap_admission_count', 0) > 0:
            justification_parts.append(
                f"Admits uncertainty: {metadata['knowledge_gap_admission_count']}"
            )

        if metadata.get('expertise_domains_count', 0) > 0:
            justification_parts.append(
                f"Claimed expertise in: {', '.join(metadata.get('claimed_expertise_domains', []))}"
            )

        # Update metadata with tier counts
        metadata['extreme_count'] = extreme_count
        metadata['tier1_count'] = total_tier1
        metadata['tier2_count'] = total_tier2
        metadata['humility_count'] = total_humility
        metadata['total_arrogance'] = total_arrogance

        return FactorScore(
            factor_name=FactorName.KNOW_IT_ALL,
            score=round(score, 2),
            confidence=confidence,
            justification="; ".join(justification_parts) if justification_parts else "No significant patterns",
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
            AgentResponse with hybrid analysis results (DETECTION scores - high know-it-all = high score)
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
                    factors_targeted=[FactorName.KNOW_IT_ALL]
                ),
                transcript=[TranscriptSegment(
                    speaker="candidate",
                    text=transcript or ""
                )],
                factors_to_analyze=[FactorName.KNOW_IT_ALL]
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
                    logger.info(
                        f"LLM analysis: score={llm_score.score:.2f}, "
                        f"confidence={llm_score.confidence:.2f}"
                    )
            except Exception as e:
                logger.warning(f"LLM analysis failed, using rule-based only: {e}")

            # 2. Get rule-based analysis (already inverted)
            rule_score = self._apply_rules(
                transcript_text=transcript_text,
                question_text=request.question.question_text
            )
            logger.info(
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

                # Combined justification with assessment (INVERTED)
                if final_score >= 8:
                    assessment = "Strong intellectual humility (HIGH humility)"
                elif final_score >= 6:
                    assessment = "Balanced confidence with some humility"
                elif final_score >= 4:
                    assessment = "Mixed confidence and know-it-all tendencies"
                elif final_score >= 2:
                    assessment = "Frequent know-it-all behavior (LOW humility)"
                else:
                    assessment = "Extreme know-it-all, refuses uncertainty (VERY LOW humility)"

                justification = f"LLM: {llm_score.justification} | Rules: {rule_score.justification} | {assessment}"

                merged_score = FactorScore(
                    factor_name=FactorName.KNOW_IT_ALL,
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
            error_msg = f"KnowItAll analysis failed: {str(e)}"
            logger.error(error_msg, exc_info=True)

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