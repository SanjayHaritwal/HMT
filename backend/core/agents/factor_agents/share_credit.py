# """
# ShareCredit Factor Agent.

# This agent evaluates the candidate's willingness to acknowledge others'
# contributions and share credit for achievements. It assesses genuine
# credit-sharing versus token mentions or excessive self-attribution.

# Scoring Rubric:
# - 8-10: Consistently acknowledges others' contributions with specific examples
# - 6-7:  Mentions team effort and gives some credit to others
# - 4-5:  Mixed - some team mentions but also self-focused claims
# - 2-3:  Primarily self-attributing with minimal acknowledgment of others
# - 0-1:  Exclusively claims personal credit, no recognition of team

# The agent combines LLM-based analysis with rule-based pattern matching
# to detect credit-sharing behaviors and team acknowledgment.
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


# class ShareCreditAgent(LLMAgent):
#     """
#     Agent for evaluating credit-sharing and team acknowledgment.

#     This agent assesses how well candidates recognize and acknowledge
#     the contributions of others, particularly in team settings.
#     """

#     # Credit-sharing patterns (positive indicators) - EXPANDED FOR BETTER DETECTION
#     CREDIT_PATTERNS = {
#         'explicit_credit': [
#             # Tier 1: Strong explicit credit (EXPANDED for better detection)
#             r'\b(?:thanks? to|credit (?:goes )?to|couldn\'?t have (?:done|achieved) (?:it )?without)\b',
#             r'\b(?:with (?:the )?help (?:of|from)|helped by|supported by|assisted by)\b',
#             r'\b(?:because of|due to|enabled by|made possible by)\b',
#             r'\b(?:they|he|she|colleague|teammate) (?:really )?(?:helped|contributed|made it possible)\b',
#             r'\b(?:grateful|thankful|owe (?:it )?to|indebted to)\b',
#             r'\ball thanks to\b',
#             r'\b(?:huge|major) shout(?:-out)? to\b',
#             r'\b(?:with guidance from|under the guidance of)\b',
#             r'\b(?:appreciate|value|recognize) (?:the )?(?:help|support|contribution)\b',
#             r'\b(?:their|his|her) (?:idea|work|design|code|effort|contribution)\b',
#             r'\b(?:wouldn\'?t|couldn\'?t) (?:have )?(done|succeeded|achieved) (?:it )?without\b',
#             r'\b(?:all credit|full credit|credit) (?:goes )?to (?:them|him|her)\b',
#             r'\b(?:they did|he did|she did) (?:the|most of the|all the)\b',
#             r'\b(?:big|huge|major) (?:thanks|shoutout|credit) to\b',
#             r'\b(?:props to|kudos to|hat tip to|acknowledgment to)\b',
#             r'\b(?:inspired by|built on|learned from|guided by)\b',
#             r'\b(?:their expertise|their knowledge|their skills) (?:was|were) (?:crucial|key|essential)\b',
#             r'\b(?:leaned on|relied on|depended on) (?:them|him|her|the team)\b',
#             # NEW: Catch "success came from", "recognition belongs to"
#             r'\b(?:success|achievement|victory|win) (?:really )?(?:came|comes) from (?:everyone|them|the team|their)\b',
#             r'\b(?:recognition|credit|award|praise) (?:really )?belongs to (?:everyone|them|the team|their)\b',
#             r'\b(?:was|were) (?:brilliant|amazing|exceptional|outstanding|excellent)\b',  # Specific praise
#             r'\bexceeded (?:our |my )?expectations\b',  # Positive evaluation of others
#         ],
#         'team_achievement': [
#             # Tier 2: Team effort mentions (20 patterns)
#             r'\b(?:(?:our|the) team|we as a team|team effort|collective effort)\b',
#             r'\b(?:we (?:all )?(?:worked|collaborated|achieved|accomplished|succeeded))\b',
#             r'\b(?:together (?:we|with)|collaborative|jointly|combined efforts?)\b',
#             r'\b(?:group achievement|shared success|team success|collective win)\b',
#             r'\b(?:team (?:really )?(?:pulled through|came together|delivered|succeeded))\b',
#             r'\b(?:collaboration (?:with|between)|coordinated (?:with|effort))\b',
#             r'\b(?:cross-functional|multi-team|inter-team) (?:effort|collaboration|work)\b',
#             r'\b(?:everyone|whole team|entire team) (?:contributed|pitched in|helped)\b',
#             r'\b(?:team\'?s|our) (?:combined|collective|joint) (?:effort|work|success)\b',
#             r'\b(?:working|partnering|collaborating) (?:closely )?with (?:the team|others)\b',
#             r'\b(?:group|team) (?:brainstorming|discussion|collaboration|synergy)\b',
#             r'\b(?:it|this) was (?:a |an )?(?:team|group|collective|joint) (?:effort|achievement)\b',
#             r'\b(?:we|us) (?:as a )?(?:unit|whole|group|team)\b',
#             r'\b(?:our|the) (?:shared|common|collective) (?:goal|vision|objective)\b',
#             r'\b(?:pooled|combined|joined) (?:our )?(?:resources|efforts|expertise|knowledge)\b',
#             r'\b(?:team|group|collective) (?:dynamic|chemistry|collaboration|coordination)\b',
#             r'\b(?:distributed|shared|divided) (?:the )?(?:work|tasks|responsibilities)\b',
#             r'\b(?:each|every) (?:team )?member (?:contributed|played a role|helped)\b',
#             r'\b(?:with|through) the support of (?:our|the) (?:ops|design|engineering|product) team\b',
#             r'\b(?:our partners|cross-functional teams) (?:were|proved) (?:critical|essential)\b',
#             r'\b(?:mutual|reciprocal|two-way) (?:support|collaboration|effort)\b',
#             r'\b(?:win|success|achievement) for (?:the |our )?team\b',
#         ],
#         'individual_acknowledgment': [
#             # Tier 1: Naming specific people (20+ patterns) - IMPROVED to catch more name mentions
#             r'\b(?:my (?:colleague|teammate|manager|mentor|lead|senior)|(?:a )?team member) (?:\w+ )?(?:suggested|helped|contributed|provided)\b',
#             r'\b(?:one of|another) (?:my )?(?:colleague|teammate|peer) (?:came up with|had the idea|figured out)\b',
#             r'\b(?:learned|got help|received guidance|was mentored|was coached) (?:from|by)\b',
#             r'\b[A-Z]\w+\'?s (?:idea|suggestion|design|work|code|approach|solution|expertise|help)\b',  # Possessive names
#             r'\b[A-Z]\w+\'?s (?:technical|frontend|backend|QA|design|architecture|engineering|data) (?:work|skills|expertise|decisions?|optimizations?)\b',  # Tech-specific
#             r'\b(?:asked|consulted|reached out to) (?:\w+ |my )?(?:colleague|teammate|mentor|expert)\b',
#             r'\b(?:input|feedback|advice|guidance) from (?:\w+ |my )?(?:colleague|peer|senior|manager)\b',
#             r'\b(?:worked (?:closely )?with|paired with|collaborated with) [A-Z]\w+\b',  # Specific capitalized name
#             r'\b[A-Z]\w+ (?:was|proved|is) (?:invaluable|crucial|instrumental|key|essential|brilliant|amazing|excellent)\b',
#             r'\b(?:leverage|leveraged|used|applied) [A-Z]\w+\'?s (?:expertise|knowledge|skills|experience)\b',
#             r'\b(?:benefited from|gained from) [A-Z]\w+\'?s (?:help|support|guidance|mentorship)\b',
#             r'\b[A-Z]\w+ (?:taught|showed|explained|demonstrated|designed|handled|created|built) (?:me|us|the team|all|everything)\b',
#             r'\b(?:couldn\'?t have done it without) [A-Z]\w+\b',
#             r'\b[A-Z]\w+ (?:deserves|gets|earned) (?:the )?credit\b',
#             r'\b(?:shoutout|props|thanks|acknowledge) to [A-Z]\w+\b',
#             r'\b[A-Z]\w+ (?:really )?(?:helped|supported|guided|mentored|enabled) (?:me|us)\b',
#             r'\b(?:want to|need to|have to) (?:specifically )?(?:acknowledge|recognize|thank|mention|credit) [A-Z]\w+\b',  # Explicit acknowledgment
#             r'\b[A-Z]\w+ (?:caught|found|prevented|fixed|solved|resolved)\b',  # Specific contribution verbs
#             r'\b[A-Z]\w+ (?:made|created|designed|built|architected|optimized)\b',  # Creation verbs
#             r'\b(?:person|every|each) (?:person |member )?on (?:this|the|our) team\b',  # Team member references
#         ],
#         'shared_responsibility': [
#             # Tier 3: Shared work indicators (10 patterns)
#             r'\b(?:we (?:all )?(?:share|split|divide[d]?) (?:the )?(work|responsibility|tasks?))\b',
#             r'\b(?:everyone (?:played|had) (?:a )?(?:role|part|contribution))\b',
#             r'\b(?:it was a joint|combined|shared) (?:effort|project|initiative)\b',
#             r'\b(?:distributed|delegated|allocated) (?:tasks|work|responsibilities)\b',
#             r'\b(?:each|every) (?:person|member) (?:owned|handled|took) (?:a |their )(?:part|piece|section)\b',
#             r'\b(?:collaborative|cooperative|team-based) (?:approach|work|effort)\b',
#             r'\b(?:different|various) (?:people|members|teammates) (?:contributed|handled)\b',
#             r'\b(?:no single|not one) person (?:did|could do|was responsible for) (?:it all|everything)\b',
#             r'\b(?:multiple|many|several) (?:contributors|people|members) (?:involved|participated)\b',
#             r'\b(?:shared|collective|joint) (?:ownership|accountability|responsibility)\b',
#         ]
#     }

#     # Solo/self-attribution patterns (negative indicators) - EXPANDED
#     SOLO_PATTERNS = {
#         'exclusive_claims': [
#             # Strong solo claims (15 patterns)
#             r'\bI (?:single-handedly|alone|by myself|personally|independently) (?:did|built|created|achieved|completed|solved)\b',
#             r'\b(?:all|entirely|solely|only|purely|completely) (?:my|me)\b',
#             r'\bI (?:was|am) (?:the )?(?:only one|sole person) (?:who|to)\b',
#             r'\bI did (?:it |this |that )?(?:all |everything |the whole thing)?(?:alone|myself|independently)\b',
#             r'\b(?:no one|nobody) else (?:did|contributed|helped|was involved)\b',
#             r'\bI (?:was|am) (?:the )?(?:sole|only) (?:contributor|developer|designer|architect)\b',
#             r'\b(?:100%|completely|totally|entirely) (?:my|me|mine)\b',
#             r'\bI took (?:all |full )?(?:responsibility|ownership|charge) (?:of|for) (?:everything|it all)\b',
#             r'\b(?:everything|all of it) was (?:done |completed |built )?by me\b',
#             r'\bI (?:owned|controlled|managed) (?:the )?(?:entire|whole|complete) (?:project|process)\b',
#             r'\b(?:without|with no) (?:any |significant )?(?:help|assistance|support|input) (?:from others|from anyone)\b',
#             r'\bI (?:handled|managed|completed) (?:every|all) (?:aspect|part|piece|detail)\b',
#             r'\bstart to finish,? (?:it was )?all me\b',
#             r'\b(?:my|I) (?:solo|individual|independent) (?:work|project|effort|achievement)\b',
#             r'\bI (?:never|didn\'?t) (?:need|require|use|get) (?:any )?help\b',
#         ],
#         'possessive_claims': [
#             # Self-attribution without team (10 patterns)
#             r'\b(?:my|I) (?:idea|concept|innovation|invention|solution|approach)\b(?! (?:was|came) (?:from|inspired))',
#             r'\bI (?:came up with|invented|created|developed|designed) (?:the|this|that)\b',
#             r'\b(?:my|I) (?:creation|design|architecture|implementation)\b',
#             r'\bI (?:built|made|wrote|coded|developed) (?:it |this |that |the )?(?:all |everything)?(?:from scratch)?\b',
#             r'\b(?:my|I) (?:breakthrough|discovery|finding|insight)\b',
#             r'\bI (?:figured out|solved|cracked|resolved) (?:the|this|that) (?:by myself|on my own)\b',
#             r'\b(?:my|I) (?:unique|novel|original|innovative) (?:approach|solution|method)\b',
#             r'\bI (?:pioneered|innovated|originated|initiated) (?:this|that|the)\b',
#             r'\b(?:my|I) (?:proprietary|exclusive|signature) (?:method|technique|approach)\b',
#             r'\bI (?:am|was) (?:the )?(?:originator|creator|inventor|author) of\b',
#         ],
#         'dismissive_team_refs': [
#             # CRITICAL: Team words used in negative/dismissive contexts (NEW)
#             r'\b(?:team|others|they) (?:would have |would\'ve )?(?:failed|struggled|couldn\'?t) (?:without|if not for) (?:me|my)\b',
#             r'\b(?:succeeded|completed|achieved) (?:entirely|solely|only|purely) (?:because of|due to) (?:me|my|I)\b',
#             r'\b(?:steering|guiding|directing|managing|leading) (?:them|the team|everyone|others) (?:constantly|all the time)\b',
#             r'\b(?:had to|needed to) (?:basically |essentially )?(?:rewrite|redo|fix|correct) (?:everyone\'?s?|their|all the)\b',
#             r'\b(?:team|others|they) (?:couldn\'?t|didn\'?t|failed to) (?:meet|understand|achieve) my (?:standards|expectations|vision)\b',
#             r'\b(?:carried|saved|rescued) the (?:team|project|group)\b',
#             r'\b(?:team|project|others) (?:needed|required|depended on) (?:me|my) (?:to|for)\b',
#             r'\bonly (?:I|one) who (?:really |truly )?(?:understands?|knows?|can|could)\b',
#         ],
#     }

#     # Pronoun patterns for analysis
#     PRONOUN_PATTERNS = {
#         'first_person_singular': r'\b(?:I|me|my|mine|myself)\b',
#         'first_person_plural': r'\b(?:we|us|our|ours|ourselves)\b',
#         'team_references': r'\b(?:team|colleague|teammates?|coworkers?|collaborators?)\b',
#     }

#     def __init__(self):
#         """Initialize ShareCredit agent with factor-specific configuration."""
#         super().__init__(
#             agent_id="share_credit_agent",
#             factors=[FactorName.SHARE_CREDIT],
#             config={
#                 "model": "gpt-5-mini",  # FIXED: OpenAI format, not OpenRouter
#                 "temperature": 1.0,  # gpt-5-mini only supports 1.0
#                 "max_tokens": 5000  # INCREASED for reasoning model
#             }
#         )

#         # Compile regex patterns for efficiency
#         self._credit_patterns_compiled = {
#             category: [re.compile(pattern, re.IGNORECASE)
#                       for pattern in patterns]
#             for category, patterns in self.CREDIT_PATTERNS.items()
#         }

#         self._solo_patterns_compiled = {
#             category: [re.compile(pattern, re.IGNORECASE)
#                       for pattern in patterns]
#             for category, patterns in self.SOLO_PATTERNS.items()
#         }

#         self._pronoun_patterns_compiled = {
#             name: re.compile(pattern, re.IGNORECASE)
#             for name, pattern in self.PRONOUN_PATTERNS.items()
#         }

#         logger.info(f"Initialized {self.agent_id}")

#     def _count_pronoun_usage(self, transcript: str) -> Dict[str, any]:
#         """
#         ENHANCED: Count I vs We/Team pronouns to measure credit sharing.
#         Requires specific names for high scores.

#         Returns:
#             {
#                 'self_pronouns': int,
#                 'team_pronouns': int,
#                 'ratio': float,
#                 'has_names': bool,
#                 'named_people': List[str]
#             }
#         """
#         transcript_lower = transcript.lower()

#         # Self-focused pronouns
#         i_count = len(re.findall(r'\bI\b', transcript, re.IGNORECASE))
#         my_count = len(re.findall(r'\b(?:my|mine)\b', transcript_lower))

#         # Team-focused pronouns
#         we_count = len(re.findall(r'\b(?:we|us|our)\b', transcript_lower))
#         they_count = len(re.findall(r'\b(?:they|them|their)\b', transcript_lower))
#         team_count = transcript_lower.count("team")

#         # Find specific names (capitalized words followed by action verbs)
#         name_patterns = [
#             r'\b([A-Z][a-z]+)\s+(?:helped|did|contributed|created|built|designed|suggested|figured)',
#             r'\b(?:with|from|to|by)\s+([A-Z][a-z]+)(?:\s+and\s+[A-Z][a-z]+)?',
#             r'\b(?:thanks to|credit to|helped by)\s+([A-Z][a-z]+)',
#             r'\b([A-Z][a-z]+)\'s\s+(?:idea|work|help|contribution)',
#         ]

#         named_people = set()
#         for pattern in name_patterns:
#             matches = re.finditer(pattern, transcript)
#             for match in matches:
#                 name = match.group(1)
#                 # Filter out common words that aren't names
#                 if name.lower() not in ['i', 'the', 'this', 'that', 'when', 'where', 'what']:
#                     named_people.add(name)

#         self_total = i_count + my_count
#         team_total = we_count + they_count + team_count

#         # Calculate ratio (higher ratio = more self-focused)
#         ratio = self_total / max(team_total, 1)

#         # Has names if at least one specific person mentioned
#         has_names = len(named_people) > 0

#         return {
#             "self_pronouns": self_total,
#             "team_pronouns": team_total,
#             "ratio": ratio,
#             "has_names": has_names,
#             "named_people": list(named_people),
#             "name_count": len(named_people)
#         }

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

#     def _apply_rules(
#         self,
#         transcript_text: str,
#         question_text: str
#     ) -> FactorScore:
#         """
#         Apply rule-based credit-sharing detection.

#         Args:
#             transcript_text: Full transcript text
#             question_text: Question text (unused, for consistency)

#         Returns:
#             FactorScore with rule-based analysis
#         """
#         evidence_spans = []
#         metadata = defaultdict(int)

#         # Detect credit-sharing patterns (positive)
#         for category, patterns in self._credit_patterns_compiled.items():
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

#         # Detect solo/self-attribution patterns (negative)
#         for category, patterns in self._solo_patterns_compiled.items():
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

#         # Analyze pronoun usage
#         i_count = len(self._pronoun_patterns_compiled['first_person_singular'].findall(transcript_text))
#         we_count = len(self._pronoun_patterns_compiled['first_person_plural'].findall(transcript_text))
#         team_count = len(self._pronoun_patterns_compiled['team_references'].findall(transcript_text))

#         metadata['i_count'] = i_count
#         metadata['we_count'] = we_count
#         metadata['team_references_count'] = team_count
#         metadata['i_to_we_ratio'] = round(i_count / we_count, 2) if we_count > 0 else i_count

#         # ENHANCED: Use improved pronoun counting with name detection
#         pronoun_analysis = self._count_pronoun_usage(transcript_text)
#         metadata['enhanced_self_pronouns'] = pronoun_analysis['self_pronouns']
#         metadata['enhanced_team_pronouns'] = pronoun_analysis['team_pronouns']
#         metadata['enhanced_ratio'] = round(pronoun_analysis['ratio'], 2)
#         metadata['has_specific_names'] = pronoun_analysis['has_names']
#         metadata['named_people_count'] = pronoun_analysis['name_count']
#         if pronoun_analysis['named_people']:
#             metadata['named_people'] = pronoun_analysis['named_people']
#             self.logger.info(f"[share_credit] Named people: {pronoun_analysis['named_people']}")

#         # TIER-BASED SCORING LOGIC (improved from static adjustments)
#         total_explicit = metadata['explicit_credit_count']
#         total_individual = metadata['individual_acknowledgment_count']
#         total_team = metadata['team_achievement_count']
#         total_shared = metadata['shared_responsibility_count']
#         total_exclusive = metadata['exclusive_claims_count']
#         total_possessive = metadata['possessive_claims_count']
#         total_dismissive = metadata['dismissive_team_refs_count']

#         # Calculate total positive and negative signals
#         total_credit = total_explicit + total_individual
#         total_generic_team = total_team + total_shared
#         total_solo = total_exclusive + total_possessive + total_dismissive  # FIXED: Include dismissive

#         # COMPREHENSIVE LOGGING
#         self.logger.info(f"[share_credit] Pattern matches:")
#         self.logger.info(f"  Explicit credit: {total_explicit}")
#         self.logger.info(f"  Individual acknowledgment: {total_individual}")
#         self.logger.info(f"  Team achievement: {total_team}")
#         self.logger.info(f"  Shared responsibility: {total_shared}")
#         self.logger.info(f"  Exclusive claims: {total_exclusive}")
#         self.logger.info(f"  Possessive claims: {total_possessive}")
#         self.logger.info(f"  Dismissive team refs: {total_dismissive}")
#         self.logger.info(f"  Total credit signals: {total_credit}")
#         self.logger.info(f"  Total generic team: {total_generic_team}")
#         self.logger.info(f"  Total solo signals: {total_solo}")

#         # CRITICAL FIX: Check for ABSENCE of credit sharing first
#         # Detect complete lack of team language
#         text_lower = transcript_text.lower()
#         team_words = ['team', 'we', 'our', 'together', 'colleague', 'peer', 'helped', 'support']
#         has_any_team = any(word in text_lower for word in team_words)
#         text_length = len(transcript_text)

#         # TIER-BASED DECISION TREE (FIXED - detect absence of credit)
#         score = 5.0
#         confidence = 0.7

#         # PRIORITY 1: Solo/exclusive language OR complete absence of team (1.0-4.0)
#         if total_solo >= 3 or (total_solo >= 1 and not has_any_team and text_length > 100):
#             # Strong solo claims OR solo with no team mentions
#             score = 1.5
#             confidence = 0.92
#             self.logger.info(f"[share_credit] TERRIBLE: {total_solo} solo claims, no team mentions")
#         elif total_solo >= 2:
#             score = 2.5
#             confidence = 0.88
#         elif total_solo >= 1:
#             score = 3.5
#             confidence = 0.82
#         elif not has_any_team and text_length > 100 and i_count > 5:
#             # CRITICAL: No team language at all in substantial answer = poor credit sharing
#             score = 3.0
#             confidence = 0.75
#             self.logger.info(f"[share_credit] POOR: No team words, {i_count} I-mentions, length={text_length}")
#         elif not has_any_team and text_length > 50:
#             # No team language in moderate answer
#             score = 4.0
#             confidence = 0.70
#             self.logger.info(f"[share_credit] BELOW AVG: No team words, length={text_length}")

#         # PRIORITY 2: Exceptional credit-sharing (8.5-10)
#         # ENHANCED: Require specific names for scores 9+
#         has_names = pronoun_analysis['has_names']
#         name_count = pronoun_analysis['name_count']

#         if (total_credit >= 2 or (total_credit >= 1 and total_individual >= 2)) and has_names:
#             score = 9.5
#             confidence = 0.95
#             self.logger.info(f"[share_credit] EXCELLENT: {total_credit} credit + {name_count} names")
#         elif total_credit >= 2 or (total_credit >= 1 and total_individual >= 2):
#             # Has credit patterns but no names - slightly lower
#             score = 9.0
#             confidence = 0.90
#         elif (total_credit >= 1 and total_individual >= 1) and has_names:
#             score = 9.2
#             confidence = 0.92
#         elif total_credit >= 1 and total_individual >= 1:
#             score = 8.8
#             confidence = 0.88
#         elif (total_credit >= 1 or total_individual >= 3) and has_names:
#             score = 8.7
#             confidence = 0.88
#         elif total_credit >= 1 or total_individual >= 3:
#             score = 8.5
#             confidence = 0.86
#         elif total_individual >= 2 and has_names:
#             score = 8.5
#             confidence = 0.85
#         elif total_individual >= 2:
#             score = 8.0
#             confidence = 0.82

#         # PRIORITY 3: Good credit-sharing with team mentions (7.0-8.5)
#         elif total_generic_team >= 3 or (total_generic_team >= 2 and total_individual >= 1):
#             score = 8.0
#             confidence = 0.85
#         elif total_generic_team >= 2:
#             score = 7.5
#             confidence = 0.80
#         elif total_generic_team >= 1 and total_individual >= 1:
#             score = 7.2
#             confidence = 0.78
#         elif total_individual >= 1:
#             score = 7.0
#             confidence = 0.75
#         elif total_generic_team >= 1:
#             score = 6.8
#             confidence = 0.75

#         # PRIORITY 4: Moderate credit-sharing (6.0-7.0)
#         elif we_count >= 3 and i_count / we_count < 2:
#             score = 6.5
#             confidence = 0.70
#         elif we_count >= 2:
#             score = 6.2
#             confidence = 0.68

#         # Neutral - minimal signals
#         else:
#             score = 5.0
#             confidence = 0.65

#         # Pronoun ratio adjustment (fine-tune)
#         if i_count > 0 and we_count > 0:
#             ratio = i_count / we_count
#             if ratio > 4:
#                 score -= 0.5  # Slight penalty for very I-focused
#             elif ratio < 0.3:
#                 score += 0.3  # Slight bonus for very we-focused
#         elif i_count > 8 and we_count == 0 and total_solo == 0:
#             score -= 0.8  # Penalty for no "we" at all

#         # Ensure score is in valid range
#         score = max(0.0, min(10.0, score))

#         # Build justification
#         justification_parts = []
#         if total_credit > 0:
#             justification_parts.append(f"{total_credit} explicit credit instances")
#         if total_generic_team > 0:
#             justification_parts.append(f"{total_generic_team} team mentions")
#         if total_solo > 0:
#             justification_parts.append(f"{total_solo} solo claims")
#         justification_parts.append(f"I/We ratio={metadata['i_to_we_ratio']}")

#         # Join and ensure minimum 10 characters for Pydantic validation
#         justification_text = "; ".join(justification_parts)
#         if len(justification_text) < 10:
#             justification_text = f"Analysis: {justification_text}"

#         self.logger.info(f"[share_credit] Final rule score: {score} (confidence: {confidence})")

#         return FactorScore(
#             factor_name=FactorName.SHARE_CREDIT,
#             score=round(score, 2),
#             confidence=0.7,  # Rule-based confidence
#             justification=justification_text,  # Always ≥10 chars
#             evidence_spans=evidence_spans[:10],
#             agent_id=self.agent_id,
#             metadata=dict(metadata)
#         )

#     async def analyze(self, request_or_question, transcript: Optional[str] = None) -> AgentResponse:
#         """
#         Analyze transcript using hybrid LLM + rule-based approach.

#         Args:
#             request_or_question: Either an AnalysisRequest object or a question string
#             transcript: Optional transcript string (required if first arg is a question string)

#         Returns:
#             AgentResponse with hybrid analysis results or dict for backward compatibility
#         """
#         # Handle both input formats for backward compatibility
#         if isinstance(request_or_question, AnalysisRequest):
#             request = request_or_question
#         else:
#             # Convert (question, transcript) to AnalysisRequest
#             from backend.models.schemas import InterviewQuestion, TranscriptSegment
#             question_text = request_or_question if len(request_or_question) >= 10 else request_or_question.ljust(10)
#             transcript_text = transcript if transcript and transcript.strip() else "No response"
#             request = AnalysisRequest(
#                 session_id="test_session",
#                 question=InterviewQuestion(
#                     question_id="q1",
#                     question_text=question_text,
#                     factors_targeted=[FactorName.SHARE_CREDIT]
#                 ),
#                 transcript=[TranscriptSegment(
#                     speaker="candidate",
#                     text=transcript_text
#                 )],
#                 factors_to_analyze=[FactorName.SHARE_CREDIT]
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

#             # 2. Get rule-based analysis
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
#                 # DYNAMIC confidence-based weighting with boosted LLM trust
#                 # Boost LLM confidence by 1.5x to trust improved prompts more
#                 boosted_llm_conf = min(1.0, llm_score.confidence * 1.5)

#                 total_conf = boosted_llm_conf + rule_score.confidence
#                 if total_conf > 0.1:
#                     # Pure confidence-based weighting (boosted LLM gets ~75%)
#                     llm_weight = boosted_llm_conf / total_conf
#                     rule_weight = rule_score.confidence / total_conf
#                 else:
#                     # Fallback fixed weights
#                     llm_weight = 0.75
#                     rule_weight = 0.25

#                 final_score = (llm_score.score * llm_weight) + (rule_score.score * rule_weight)

#                 # Preserve strong POSITIVE rule scores (excellent credit sharing)
#                 if rule_score.score >= 7.5 and final_score < rule_score.score:
#                     self.logger.debug(
#                         "[share_credit] Preserving strong POSITIVE rule score %.2f over blended %.2f",
#                         rule_score.score,
#                         final_score,
#                     )
#                     final_score = rule_score.score

#                 # CRITICAL FIX: Preserve strong TERRIBLE rule scores (absence detection)
#                 elif rule_score.score <= 3.5 and final_score > rule_score.score:
#                     self.logger.info(
#                         f"[share_credit] Preserving strong TERRIBLE rule score {rule_score.score:.2f} over blended {final_score:.2f}"
#                     )
#                     final_score = rule_score.score

#                 # Adjust confidence based on agreement
#                 score_diff = abs(llm_score.score - rule_score.score)
#                 if score_diff <= 1.0:
#                     final_confidence = min(llm_score.confidence + 0.1, 1.0)
#                 elif score_diff <= 2.0:
#                     final_confidence = llm_score.confidence
#                 else:
#                     final_confidence = max(llm_score.confidence - 0.15, 0.5)

#                 if rule_score.score >= 7.5:
#                     final_confidence = max(final_confidence, rule_score.confidence)
                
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
                
#                 # Combined justification
#                 justification = f"LLM: {llm_score.justification} | Rules: {rule_score.justification}"
                
#                 merged_score = FactorScore(
#                     factor_name=FactorName.SHARE_CREDIT,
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
#             error_msg = f"ShareCredit analysis failed: {str(e)}"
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

    # Credit-sharing patterns (positive indicators) - EXPANDED FOR BETTER DETECTION
    CREDIT_PATTERNS = {
        'explicit_credit': [
            # Tier 1: Strong explicit credit (EXPANDED for better detection)
            r'\b(?:thanks? to|credit (?:goes )?to|couldn\'?t have (?:done|achieved) (?:it )?without)\b',
            r'\b(?:with (?:the )?help (?:of|from)|helped by|supported by|assisted by)\b',
            r'\b(?:because of|due to|enabled by|made possible by)\b',
            r'\b(?:they|he|she|colleague|teammate) (?:really )?(?:helped|contributed|made it possible)\b',
            r'\b(?:grateful|thankful|owe (?:it )?to|indebted to)\b',
            r'\ball thanks to\b',
            r'\b(?:huge|major) shout(?:-out)? to\b',
            r'\b(?:with guidance from|under the guidance of)\b',
            r'\b(?:appreciate|value|recognize) (?:the )?(?:help|support|contribution)\b',
            r'\b(?:their|his|her) (?:idea|work|design|code|effort|contribution)\b',
            r'\b(?:wouldn\'?t|couldn\'?t) (?:have )?(done|succeeded|achieved) (?:it )?without\b',
            r'\b(?:all credit|full credit|credit) (?:goes )?to (?:them|him|her)\b',
            r'\b(?:they did|he did|she did) (?:the|most of the|all the)\b',
            r'\b(?:big|huge|major) (?:thanks|shoutout|credit) to\b',
            r'\b(?:props to|kudos to|hat tip to|acknowledgment to)\b',
            r'\b(?:inspired by|built on|learned from|guided by)\b',
            r'\b(?:their expertise|their knowledge|their skills) (?:was|were) (?:crucial|key|essential)\b',
            r'\b(?:leaned on|relied on|depended on) (?:them|him|her|the team)\b',
            # NEW: Catch "success came from", "recognition belongs to"
            r'\b(?:success|achievement|victory|win) (?:really )?(?:came|comes) from (?:everyone|them|the team|their)\b',
            r'\b(?:recognition|credit|award|praise) (?:really )?belongs to (?:everyone|them|the team|their)\b',
            r'\b(?:was|were) (?:brilliant|amazing|exceptional|outstanding|excellent)\b',  # Specific praise
            r'\bexceeded (?:our |my )?expectations\b',  # Positive evaluation of others
        ],
        'team_achievement': [
            # Tier 2: Team effort mentions (20 patterns)
            r'\b(?:(?:our|the) team|we as a team|team effort|collective effort)\b',
            r'\b(?:we (?:all )?(?:worked|collaborated|achieved|accomplished|succeeded))\b',
            r'\b(?:together (?:we|with)|collaborative|jointly|combined efforts?)\b',
            r'\b(?:group achievement|shared success|team success|collective win)\b',
            r'\b(?:team (?:really )?(?:pulled through|came together|delivered|succeeded))\b',
            r'\b(?:collaboration (?:with|between)|coordinated (?:with|effort))\b',
            r'\b(?:cross-functional|multi-team|inter-team) (?:effort|collaboration|work)\b',
            r'\b(?:everyone|whole team|entire team) (?:contributed|pitched in|helped)\b',
            r'\b(?:team\'?s|our) (?:combined|collective|joint) (?:effort|work|success)\b',
            r'\b(?:working|partnering|collaborating) (?:closely )?with (?:the team|others)\b',
            r'\b(?:group|team) (?:brainstorming|discussion|collaboration|synergy)\b',
            r'\b(?:it|this) was (?:a |an )?(?:team|group|collective|joint) (?:effort|achievement)\b',
            r'\b(?:we|us) (?:as a )?(?:unit|whole|group|team)\b',
            r'\b(?:our|the) (?:shared|common|collective) (?:goal|vision|objective)\b',
            r'\b(?:pooled|combined|joined) (?:our )?(?:resources|efforts|expertise|knowledge)\b',
            r'\b(?:team|group|collective) (?:dynamic|chemistry|collaboration|coordination)\b',
            r'\b(?:distributed|shared|divided) (?:the )?(?:work|tasks|responsibilities)\b',
            r'\b(?:each|every) (?:team )?member (?:contributed|played a role|helped)\b',
            r'\b(?:with|through) the support of (?:our|the) (?:ops|design|engineering|product) team\b',
            r'\b(?:our partners|cross-functional teams) (?:were|proved) (?:critical|essential)\b',
            r'\b(?:mutual|reciprocal|two-way) (?:support|collaboration|effort)\b',
            r'\b(?:win|success|achievement) for (?:the |our )?team\b',
        ],
        'individual_acknowledgment': [
            # Tier 1: Naming specific people (20+ patterns) - IMPROVED to catch more name mentions
            r'\b(?:my (?:colleague|teammate|manager|mentor|lead|senior)|(?:a )?team member) (?:\w+ )?(?:suggested|helped|contributed|provided)\b',
            r'\b(?:one of|another) (?:my )?(?:colleague|teammate|peer) (?:came up with|had the idea|figured out)\b',
            r'\b(?:learned|got help|received guidance|was mentored|was coached) (?:from|by)\b',
            r'\b[A-Z]\w+\'?s (?:idea|suggestion|design|work|code|approach|solution|expertise|help)\b',  # Possessive names
            r'\b[A-Z]\w+\'?s (?:technical|frontend|backend|QA|design|architecture|engineering|data) (?:work|skills|expertise|decisions?|optimizations?)\b',  # Tech-specific
            r'\b(?:asked|consulted|reached out to) (?:\w+ |my )?(?:colleague|teammate|mentor|expert)\b',
            r'\b(?:input|feedback|advice|guidance) from (?:\w+ |my )?(?:colleague|peer|senior|manager)\b',
            r'\b(?:worked (?:closely )?with|paired with|collaborated with) [A-Z]\w+\b',  # Specific capitalized name
            r'\b[A-Z]\w+ (?:was|proved|is) (?:invaluable|crucial|instrumental|key|essential|brilliant|amazing|excellent)\b',
            r'\b(?:leverage|leveraged|used|applied) [A-Z]\w+\'?s (?:expertise|knowledge|skills|experience)\b',
            r'\b(?:benefited from|gained from) [A-Z]\w+\'?s (?:help|support|guidance|mentorship)\b',
            r'\b[A-Z]\w+ (?:taught|showed|explained|demonstrated|designed|handled|created|built) (?:me|us|the team|all|everything)\b',
            r'\b(?:couldn\'?t have done it without) [A-Z]\w+\b',
            r'\b[A-Z]\w+ (?:deserves|gets|earned) (?:the )?credit\b',
            r'\b(?:shoutout|props|thanks|acknowledge) to [A-Z]\w+\b',
            r'\b[A-Z]\w+ (?:really )?(?:helped|supported|guided|mentored|enabled) (?:me|us)\b',
            r'\b(?:want to|need to|have to) (?:specifically )?(?:acknowledge|recognize|thank|mention|credit) [A-Z]\w+\b',  # Explicit acknowledgment
            r'\b[A-Z]\w+ (?:caught|found|prevented|fixed|solved|resolved)\b',  # Specific contribution verbs
            r'\b[A-Z]\w+ (?:made|created|designed|built|architected|optimized)\b',  # Creation verbs
            r'\b(?:person|every|each) (?:person |member )?on (?:this|the|our) team\b',  # Team member references
        ],
        'shared_responsibility': [
            # Tier 3: Shared work indicators (10 patterns)
            r'\b(?:we (?:all )?(?:share|split|divide[d]?) (?:the )?(work|responsibility|tasks?))\b',
            r'\b(?:everyone (?:played|had) (?:a )?(?:role|part|contribution))\b',
            r'\b(?:it was a joint|combined|shared) (?:effort|project|initiative)\b',
            r'\b(?:distributed|delegated|allocated) (?:tasks|work|responsibilities)\b',
            r'\b(?:each|every) (?:person|member) (?:owned|handled|took) (?:a |their )(?:part|piece|section)\b',
            r'\b(?:collaborative|cooperative|team-based) (?:approach|work|effort)\b',
            r'\b(?:different|various) (?:people|members|teammates) (?:contributed|handled)\b',
            r'\b(?:no single|not one) person (?:did|could do|was responsible for) (?:it all|everything)\b',
            r'\b(?:multiple|many|several) (?:contributors|people|members) (?:involved|participated)\b',
            r'\b(?:shared|collective|joint) (?:ownership|accountability|responsibility)\b',
        ]
    }

    # Solo/self-attribution patterns (negative indicators) - EXPANDED
    SOLO_PATTERNS = {
        'exclusive_claims': [
            # Strong solo claims (15 patterns)
            r'\bI (?:single-handedly|alone|by myself|personally|independently) (?:did|built|created|achieved|completed|solved)\b',
            r'\b(?:all|entirely|solely|only|purely|completely) (?:my|me)\b',
            r'\bI (?:was|am) (?:the )?(?:only one|sole person) (?:who|to)\b',
            r'\bI did (?:it |this |that )?(?:all |everything |the whole thing)?(?:alone|myself|independently)\b',
            r'\b(?:no one|nobody) else (?:did|contributed|helped|was involved)\b',
            r'\bI (?:was|am) (?:the )?(?:sole|only) (?:contributor|developer|designer|architect)\b',
            r'\b(?:100%|completely|totally|entirely) (?:my|me|mine)\b',
            r'\bI took (?:all |full )?(?:responsibility|ownership|charge) (?:of|for) (?:everything|it all)\b',
            r'\b(?:everything|all of it) was (?:done |completed |built )?by me\b',
            r'\bI (?:owned|controlled|managed) (?:the )?(?:entire|whole|complete) (?:project|process)\b',
            r'\b(?:without|with no) (?:any |significant )?(?:help|assistance|support|input) (?:from others|from anyone)\b',
            r'\bI (?:handled|managed|completed) (?:every|all) (?:aspect|part|piece|detail)\b',
            r'\bstart to finish,? (?:it was )?all me\b',
            r'\b(?:my|I) (?:solo|individual|independent) (?:work|project|effort|achievement)\b',
            r'\bI (?:never|didn\'?t) (?:need|require|use|get) (?:any )?help\b',
        ],
        'possessive_claims': [
            # Self-attribution without team (10 patterns)
            r'\b(?:my|I) (?:idea|concept|innovation|invention|solution|approach)\b(?! (?:was|came) (?:from|inspired))',
            r'\bI (?:came up with|invented|created|developed|designed) (?:the|this|that)\b',
            r'\b(?:my|I) (?:creation|design|architecture|implementation)\b',
            r'\bI (?:built|made|wrote|coded|developed) (?:it |this |that |the )?(?:all |everything)?(?:from scratch)?\b',
            r'\b(?:my|I) (?:breakthrough|discovery|finding|insight)\b',
            r'\bI (?:figured out|solved|cracked|resolved) (?:the|this|that) (?:by myself|on my own)\b',
            r'\b(?:my|I) (?:unique|novel|original|innovative) (?:approach|solution|method)\b',
            r'\bI (?:pioneered|innovated|originated|initiated) (?:this|that|the)\b',
            r'\b(?:my|I) (?:proprietary|exclusive|signature) (?:method|technique|approach)\b',
            r'\bI (?:am|was) (?:the )?(?:originator|creator|inventor|author) of\b',
        ],
        'dismissive_team_refs': [
            # CRITICAL: Team words used in negative/dismissive contexts (NEW)
            r'\b(?:team|others|they) (?:would have |would\'ve )?(?:failed|struggled|couldn\'?t) (?:without|if not for) (?:me|my)\b',
            r'\b(?:succeeded|completed|achieved) (?:entirely|solely|only|purely) (?:because of|due to) (?:me|my|I)\b',
            r'\b(?:steering|guiding|directing|managing|leading) (?:them|the team|everyone|others) (?:constantly|all the time)\b',
            r'\b(?:had to|needed to) (?:basically |essentially )?(?:rewrite|redo|fix|correct) (?:everyone\'?s?|their|all the)\b',
            r'\b(?:team|others|they) (?:couldn\'?t|didn\'?t|failed to) (?:meet|understand|achieve) my (?:standards|expectations|vision)\b',
            r'\b(?:carried|saved|rescued) the (?:team|project|group)\b',
            r'\b(?:team|project|others) (?:needed|required|depended on) (?:me|my) (?:to|for)\b',
            r'\bonly (?:I|one) who (?:really |truly )?(?:understands?|knows?|can|could)\b',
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
                "model": "gpt-5-mini",  # FIXED: OpenAI format, not OpenRouter
                "temperature": 1.0,  # gpt-5-mini only supports 1.0
                "max_tokens": 5000  # INCREASED for reasoning model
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

        # TIER-BASED SCORING LOGIC (improved from static adjustments)
        total_explicit = metadata['explicit_credit_count']
        total_individual = metadata['individual_acknowledgment_count']
        total_team = metadata['team_achievement_count']
        total_shared = metadata['shared_responsibility_count']
        total_exclusive = metadata['exclusive_claims_count']
        total_possessive = metadata['possessive_claims_count']
        total_dismissive = metadata['dismissive_team_refs_count']

        # Calculate total positive and negative signals
        total_credit = total_explicit + total_individual
        total_generic_team = total_team + total_shared
        total_solo = total_exclusive + total_possessive + total_dismissive  # FIXED: Include dismissive

        # COMPREHENSIVE LOGGING
        self.logger.info(f"[share_credit] Pattern matches:")
        self.logger.info(f"  Explicit credit: {total_explicit}")
        self.logger.info(f"  Individual acknowledgment: {total_individual}")
        self.logger.info(f"  Team achievement: {total_team}")
        self.logger.info(f"  Shared responsibility: {total_shared}")
        self.logger.info(f"  Exclusive claims: {total_exclusive}")
        self.logger.info(f"  Possessive claims: {total_possessive}")
        self.logger.info(f"  Dismissive team refs: {total_dismissive}")
        self.logger.info(f"  Total credit signals: {total_credit}")
        self.logger.info(f"  Total generic team: {total_generic_team}")
        self.logger.info(f"  Total solo signals: {total_solo}")

        # CRITICAL FIX: Check for ABSENCE of credit sharing first
        # Detect complete lack of team language
        text_lower = transcript_text.lower()
        team_words = ['team', 'we', 'our', 'together', 'colleague', 'peer', 'helped', 'support']
        has_any_team = any(word in text_lower for word in team_words)
        text_length = len(transcript_text)

        # TIER-BASED DECISION TREE (FIXED - detect absence of credit)
        score = 5.0
        confidence = 0.7

        # PRIORITY 1: Solo/exclusive language OR complete absence of team (1.0-4.0)
        if total_solo >= 3 or (total_solo >= 1 and not has_any_team and text_length > 100):
            # Strong solo claims OR solo with no team mentions
            score = 1.5
            confidence = 0.92
            self.logger.info(f"[share_credit] TERRIBLE: {total_solo} solo claims, no team mentions")
        elif total_solo >= 2:
            score = 2.5
            confidence = 0.88
        elif total_solo >= 1:
            score = 3.5
            confidence = 0.82
        elif not has_any_team and text_length > 100 and i_count > 5:
            # CRITICAL: No team language at all in substantial answer = poor credit sharing
            score = 3.0
            confidence = 0.75
            self.logger.info(f"[share_credit] POOR: No team words, {i_count} I-mentions, length={text_length}")
        elif not has_any_team and text_length > 50:
            # No team language in moderate answer
            score = 4.0
            confidence = 0.70
            self.logger.info(f"[share_credit] BELOW AVG: No team words, length={text_length}")

        # PRIORITY 2: Exceptional credit-sharing (8.5-10)
        elif total_credit >= 2 or (total_credit >= 1 and total_individual >= 2):
            score = 9.5
            confidence = 0.95
        elif total_credit >= 1 and total_individual >= 1:
            score = 9.0
            confidence = 0.90
        elif total_credit >= 1 or total_individual >= 3:
            score = 8.5
            confidence = 0.88
        elif total_individual >= 2:
            score = 8.3
            confidence = 0.85

        # PRIORITY 3: Good credit-sharing with team mentions (7.0-8.5)
        elif total_generic_team >= 3 or (total_generic_team >= 2 and total_individual >= 1):
            score = 8.0
            confidence = 0.85
        elif total_generic_team >= 2:
            score = 7.5
            confidence = 0.80
        elif total_generic_team >= 1 and total_individual >= 1:
            score = 7.2
            confidence = 0.78
        elif total_individual >= 1:
            score = 7.0
            confidence = 0.75
        elif total_generic_team >= 1:
            score = 6.8
            confidence = 0.75

        # PRIORITY 4: Moderate credit-sharing (6.0-7.0)
        elif we_count >= 3 and i_count / we_count < 2:
            score = 6.5
            confidence = 0.70
        elif we_count >= 2:
            score = 6.2
            confidence = 0.68

        # Neutral - minimal signals
        else:
            score = 5.0
            confidence = 0.65

        # Pronoun ratio adjustment (fine-tune)
        if i_count > 0 and we_count > 0:
            ratio = i_count / we_count
            if ratio > 4:
                score -= 0.5  # Slight penalty for very I-focused
            elif ratio < 0.3:
                score += 0.3  # Slight bonus for very we-focused
        elif i_count > 8 and we_count == 0 and total_solo == 0:
            score -= 0.8  # Penalty for no "we" at all

        # Ensure score is in valid range
        score = max(0.0, min(10.0, score))

        # Build justification
        justification_parts = []
        if total_credit > 0:
            justification_parts.append(f"{total_credit} explicit credit instances")
        if total_generic_team > 0:
            justification_parts.append(f"{total_generic_team} team mentions")
        if total_solo > 0:
            justification_parts.append(f"{total_solo} solo claims")
        justification_parts.append(f"I/We ratio={metadata['i_to_we_ratio']}")

        # Join and ensure minimum 10 characters for Pydantic validation
        justification_text = "; ".join(justification_parts)
        if len(justification_text) < 10:
            justification_text = f"Analysis: {justification_text}"

        self.logger.info(f"[share_credit] Final rule score: {score} (confidence: {confidence})")

        return FactorScore(
            factor_name=FactorName.SHARE_CREDIT,
            score=round(score, 2),
            confidence=0.7,  # Rule-based confidence
            justification=justification_text,  # Always ≥10 chars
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
                # DYNAMIC confidence-based weighting with boosted LLM trust
                # Boost LLM confidence by 1.5x to trust improved prompts more
                boosted_llm_conf = min(1.0, llm_score.confidence * 1.5)

                total_conf = boosted_llm_conf + rule_score.confidence
                if total_conf > 0.1:
                    # Pure confidence-based weighting (boosted LLM gets ~75%)
                    llm_weight = boosted_llm_conf / total_conf
                    rule_weight = rule_score.confidence / total_conf
                else:
                    # Fallback fixed weights
                    llm_weight = 0.75
                    rule_weight = 0.25

                final_score = (llm_score.score * llm_weight) + (rule_score.score * rule_weight)

                # Preserve strong POSITIVE rule scores (excellent credit sharing)
                if rule_score.score >= 7.5 and final_score < rule_score.score:
                    self.logger.debug(
                        "[share_credit] Preserving strong POSITIVE rule score %.2f over blended %.2f",
                        rule_score.score,
                        final_score,
                    )
                    final_score = rule_score.score

                # CRITICAL FIX: Preserve strong TERRIBLE rule scores (absence detection)
                elif rule_score.score <= 3.5 and final_score > rule_score.score:
                    self.logger.info(
                        f"[share_credit] Preserving strong TERRIBLE rule score {rule_score.score:.2f} over blended {final_score:.2f}"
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
