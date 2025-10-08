#!/usr/bin/env python3
"""
Apply aggressive scoring patterns to all agent rule-based methods.
This script updates feedback_acceptance and inverted factor agents.
"""

import re

# Define aggressive scoring templates for each agent type

FEEDBACK_ACCEPTANCE_RULES = '''
    def _apply_rules(self, transcript_text: str, question_text: str) -> FactorScore:
        """AGGRESSIVE rule-based feedback acceptance detection."""
        evidence_spans, metadata = self._detect_feedback_patterns(transcript_text)

        has_feedback = metadata.get('feedback_mentioned_count', 0) > 0
        receptive = metadata.get('receptive_language_count', 0)
        defensive = metadata.get('defensive_language_count', 0)
        actions_taken = metadata.get('specific_changes_count', 0)

        # AGGRESSIVE SCORING
        if not has_feedback:
            score, confidence, justification = 5.0, 0.50, "No feedback discussed"
        elif receptive >= 2 and actions_taken >= 1:
            score, confidence, justification = 8.5, 0.90, f"Strong acceptance: {receptive} receptive, {actions_taken} actions"
        elif receptive >= 1 and actions_taken >= 1:
            score, confidence, justification = 7.5, 0.85, f"Good acceptance: {receptive} receptive, {actions_taken} actions"
        elif receptive >= 1:
            score, confidence, justification = 6.5, 0.75, f"Some acceptance: {receptive} receptive signals"
        elif defensive >= 2:
            score, confidence, justification = 2.5, 0.85, f"Strong rejection: {defensive} defensive"
        elif defensive >= 1:
            score, confidence, justification = 4.0, 0.75, f"Some defensiveness: {defensive} indicators"
        else:
            score, confidence, justification = 6.0, 0.70, "Feedback mentioned, neutral response"

        metadata['total_receptive'] = receptive
        metadata['total_defensive'] = defensive

        logger.debug(f"AGGRESSIVE FeedbackAcceptance: score={score:.2f}, conf={confidence:.2f}")

        return FactorScore(
            factor_name=FactorName.FEEDBACK_ACCEPTANCE,
            score=round(score, 2),
            confidence=round(confidence, 2),
            justification=justification,
            evidence_spans=evidence_spans[:10],
            agent_id=self.agent_id,
            metadata=metadata
        )
'''

INVERTED_FACTOR_RULES_TEMPLATE = '''
    def _apply_rules(self, transcript_text: str, question_text: str) -> FactorScore:
        """
        AGGRESSIVE rule-based {NEGATIVE_BEHAVIOR} detection (INVERTED FACTOR).

        HIGH score = {NEGATIVE_BEHAVIOR} detected (inverts to LOW humility)
        LOW score = NO {NEGATIVE_BEHAVIOR} detected (inverts to HIGH humility)
        """
        evidence_spans, metadata = self._analyze_{FACTOR_NAME}(transcript_text)

        strong_negative = metadata.get('{STRONG_NEGATIVE}_count', 0)
        moderate_negative = metadata.get('{MODERATE_NEGATIVE}_count', 0)
        strong_positive = metadata.get('{STRONG_POSITIVE}_count', 0)

        # AGGRESSIVE DETECTION - return extremes
        if strong_negative >= 2:
            score, confidence, justification = 9.5, 0.95, f"Heavy {NEGATIVE_BEHAVIOR}: {strong_negative} strong indicators"
        elif strong_negative >= 1:
            score, confidence, justification = 8.5, 0.90, f"Strong {NEGATIVE_BEHAVIOR}: {strong_negative} indicators"
        elif moderate_negative >= 3:
            score, confidence, justification = 7.0, 0.80, f"Moderate {NEGATIVE_BEHAVIOR}: {moderate_negative} indicators"
        elif strong_positive >= 2:
            score, confidence, justification = 1.5, 0.90, f"No {NEGATIVE_BEHAVIOR}, strong {POSITIVE_BEHAVIOR}"
        elif strong_positive >= 1 or moderate_negative == 0:
            score, confidence, justification = 2.5, 0.80, f"Low {NEGATIVE_BEHAVIOR}"
        else:
            score, confidence, justification = 5.0, 0.60, "Neutral, no clear signals"

        metadata['total_negative'] = strong_negative + moderate_negative
        metadata['total_positive'] = strong_positive

        logger.debug(f"AGGRESSIVE {FACTOR_NAME}: score={score:.2f}, conf={confidence:.2f} (INVERTED)")

        return FactorScore(
            factor_name=FactorName.{FACTOR_NAME_UPPER},
            score=round(score, 2),
            confidence=round(confidence, 2),
            justification=justification,
            evidence_spans=evidence_spans[:10],
            agent_id=self.agent_id,
            metadata=metadata
        )
'''

print("✅ Template created. Apply manually to:")
print("1. feedback_acceptance.py")
print("2. brag_flag.py - replace {NEGATIVE_BEHAVIOR}='bragging', {FACTOR_NAME}='brag_flag'")
print("3. blame_shift.py - replace {NEGATIVE_BEHAVIOR}='blame-shifting', {FACTOR_NAME}='blame_shift'")
print("4. know_it_all.py - replace {NEGATIVE_BEHAVIOR}='arrogance', {FACTOR_NAME}='know_it_all'")
