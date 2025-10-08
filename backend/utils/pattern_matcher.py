"""
PatternMatcher - Robust pattern matching with tiered detection and logging.

This utility provides consistent pattern matching across all factor agents,
with detailed logging, confidence scoring, and evidence extraction.
"""

import logging
import re
from typing import Dict, List, Tuple, Any

logger = logging.getLogger(__name__)


class PatternMatcher:
    """
    Robust pattern matching with tiered detection.

    Patterns are organized into 3 tiers:
    - Tier 1: Highest confidence patterns (explicit, specific)
    - Tier 2: Medium confidence patterns (clear but less specific)
    - Tier 3: Low confidence patterns (generic, could be false positive)

    Scoring:
    - Each tier 1 match: +3.0 points
    - Each tier 2 match: +1.5 points
    - Each tier 3 match: +0.5 points
    - Base score: 5.0 (neutral)
    - Max score: 10.0, Min score: 1.0
    """

    def __init__(self, factor_name: str, patterns: Dict[str, List[str]]):
        """
        Initialize pattern matcher.

        Args:
            factor_name: Name of the factor (for logging)
            patterns: Dictionary with keys 'tier1', 'tier2', 'tier3'
                     Each contains list of pattern strings
        """
        self.factor_name = factor_name
        self.patterns = patterns

        # Validate patterns structure
        required_tiers = ['tier1', 'tier2', 'tier3']
        for tier in required_tiers:
            if tier not in patterns:
                logger.warning(f"[{factor_name}] Missing {tier} patterns, using empty list")
                self.patterns[tier] = []

        logger.debug(f"[{factor_name}] Initialized PatternMatcher: "
                    f"T1={len(self.patterns['tier1'])}, "
                    f"T2={len(self.patterns['tier2'])}, "
                    f"T3={len(self.patterns['tier3'])}")

    def match(self, text: str) -> Dict[str, Any]:
        """
        Match all patterns against text and return detailed results.

        Args:
            text: Text to search for patterns

        Returns:
            Dictionary with:
            - tier1_matches: int
            - tier2_matches: int
            - tier3_matches: int
            - matched_phrases: List[str] - actual phrases found
            - total_score: float (1.0-10.0)
            - confidence: float (0.0-1.0)
            - evidence: List[str] - text spans containing matches
        """
        text_lower = text.lower()

        results = {
            'tier1_matches': 0,
            'tier2_matches': 0,
            'tier3_matches': 0,
            'matched_phrases': [],
            'evidence': []
        }

        # Tier 1 matches (highest confidence)
        for pattern in self.patterns['tier1']:
            if self._pattern_matches(pattern, text_lower):
                results['tier1_matches'] += 1
                results['matched_phrases'].append(pattern)

                # Extract evidence (sentence containing the pattern)
                evidence = self._extract_evidence(text, pattern)
                if evidence:
                    results['evidence'].append(evidence)

                logger.debug(f"[{self.factor_name}] ✓ Tier 1 match: '{pattern}'")

        # Tier 2 matches (medium confidence)
        for pattern in self.patterns['tier2']:
            if self._pattern_matches(pattern, text_lower):
                results['tier2_matches'] += 1
                results['matched_phrases'].append(pattern)

                evidence = self._extract_evidence(text, pattern)
                if evidence:
                    results['evidence'].append(evidence)

                logger.debug(f"[{self.factor_name}] ✓ Tier 2 match: '{pattern}'")

        # Tier 3 matches (low confidence - generic)
        for pattern in self.patterns['tier3']:
            if self._pattern_matches(pattern, text_lower):
                results['tier3_matches'] += 1
                results['matched_phrases'].append(pattern)

                logger.debug(f"[{self.factor_name}] ✓ Tier 3 match: '{pattern}'")

        # Calculate total score based on matches
        results['total_score'] = self._calculate_score(results)
        results['confidence'] = self._calculate_confidence(results)

        # Log summary
        logger.info(f"[{self.factor_name}] Pattern matching complete:")
        logger.info(f"  Tier 1: {results['tier1_matches']} matches")
        logger.info(f"  Tier 2: {results['tier2_matches']} matches")
        logger.info(f"  Tier 3: {results['tier3_matches']} matches")
        logger.info(f"  Score: {results['total_score']:.2f}, Confidence: {results['confidence']:.2f}")

        return results

    def _pattern_matches(self, pattern: str, text: str) -> bool:
        """
        Check if pattern matches text.

        Supports:
        - Simple substring matching
        - Regex patterns (if pattern starts with 'regex:')
        - Word boundary matching (if pattern wrapped in spaces)
        """
        # Regex pattern
        if pattern.startswith('regex:'):
            regex = pattern[6:]  # Remove 'regex:' prefix
            try:
                return bool(re.search(regex, text, re.IGNORECASE))
            except re.error as e:
                logger.warning(f"[{self.factor_name}] Invalid regex '{regex}': {e}")
                return False

        # Word boundary pattern (e.g., ' we ' to avoid matching 'were', 'went')
        if pattern.startswith(' ') and pattern.endswith(' '):
            # Use word boundary regex
            word = pattern.strip()
            return bool(re.search(rf'\b{re.escape(word)}\b', text, re.IGNORECASE))

        # Simple substring match
        return pattern in text

    def _extract_evidence(self, text: str, pattern: str) -> str:
        """
        Extract sentence or phrase containing the pattern as evidence.

        Returns the sentence containing the match, or a 100-char window around it.
        """
        text_lower = text.lower()
        pattern_lower = pattern.lower().strip()

        # Find pattern position
        pos = text_lower.find(pattern_lower)
        if pos == -1:
            return ""

        # Try to extract full sentence
        # Look for sentence boundaries (. ! ?) before and after
        start = max(0, text.rfind('.', 0, pos) + 1)
        start = max(start, text.rfind('!', 0, pos) + 1)
        start = max(start, text.rfind('?', 0, pos) + 1)

        end = text.find('.', pos)
        if end == -1:
            end = text.find('!', pos)
        if end == -1:
            end = text.find('?', pos)
        if end == -1:
            end = len(text)
        else:
            end += 1  # Include the punctuation

        evidence = text[start:end].strip()

        # If evidence too long, use window
        if len(evidence) > 150:
            window_start = max(0, pos - 50)
            window_end = min(len(text), pos + len(pattern) + 50)
            evidence = "..." + text[window_start:window_end].strip() + "..."

        return evidence

    def _calculate_score(self, results: Dict[str, int]) -> float:
        """
        Calculate score based on pattern matches.

        Scoring formula:
        - Base: 5.0 (neutral)
        - Each tier 1: +3.0
        - Each tier 2: +1.5
        - Each tier 3: +0.5
        - Clamped to [1.0, 10.0]
        """
        base_score = 5.0

        tier1_contribution = results['tier1_matches'] * 3.0
        tier2_contribution = results['tier2_matches'] * 1.5
        tier3_contribution = results['tier3_matches'] * 0.5

        total_score = base_score + tier1_contribution + tier2_contribution + tier3_contribution

        # Clamp to valid range
        total_score = max(1.0, min(10.0, total_score))

        return total_score

    def _calculate_confidence(self, results: Dict[str, int]) -> float:
        """
        Calculate confidence based on number and quality of matches.

        Confidence formula:
        - Base: 0.60
        - Each tier 1: +0.10 (max +0.30)
        - Each tier 2: +0.05 (max +0.15)
        - Each tier 3: +0.02 (max +0.05)
        - Clamped to [0.50, 0.95]
        """
        base_confidence = 0.60

        tier1_boost = min(0.30, results['tier1_matches'] * 0.10)
        tier2_boost = min(0.15, results['tier2_matches'] * 0.05)
        tier3_boost = min(0.05, results['tier3_matches'] * 0.02)

        confidence = base_confidence + tier1_boost + tier2_boost + tier3_boost

        # Clamp to valid range
        confidence = max(0.50, min(0.95, confidence))

        return confidence

    @staticmethod
    def create_for_factor(factor_name: str, patterns: Dict[str, List[str]]) -> 'PatternMatcher':
        """
        Factory method to create PatternMatcher for a specific factor.

        Args:
            factor_name: Name of the factor
            patterns: Pattern dictionary with tier1, tier2, tier3 keys

        Returns:
            Configured PatternMatcher instance
        """
        return PatternMatcher(factor_name, patterns)
