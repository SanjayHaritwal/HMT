"""
Enhanced Scoring Aggregator - Core scoring engine for humility assessment.

This module aggregates scores from all 10 factor agents, applies weighted averaging,
tracks cumulative scores across questions, performs statistical analysis, and generates
comprehensive scoring explanations.
"""

import logging
from typing import Dict, List, Optional, Tuple
from collections import defaultdict
import statistics
import math

logger = logging.getLogger(__name__)


class ScoringAggregator:
    """
    Aggregates and analyzes humility scores from multiple factor agents.
    
    Features:
    - Weighted aggregation of 10 factor scores
    - Per-question and cumulative scoring
    - Statistical analysis (std dev, outliers, confidence intervals)
    - Evidence collection and ranking
    - Detailed scoring explanations
    """
    
    # Factor definitions with weights - OPTIMIZED for better humility assessment
    POSITIVE_FACTORS = {
        'admit_mistake': {'weight': 1.3, 'name': 'Admit Mistake', 'inverted': False},  # Core humility signal
        'mind_change': {'weight': 1.2, 'name': 'Mind Change', 'inverted': False},  # Intellectual humility
        'share_credit': {'weight': 1.3, 'name': 'Share Credit', 'inverted': False},  # Core humility signal
        'learner_mindset': {'weight': 1.2, 'name': 'Learner Mindset', 'inverted': False},  # Growth mindset
        'feedback_acceptance': {'weight': 1.3, 'name': 'Feedback Acceptance', 'inverted': False},  # Core humility signal
        'support_growth': {'weight': 1.1, 'name': 'Support Growth', 'inverted': False},  # Supporting others
        'praise_handling': {'weight': 1.2, 'name': 'Praise Handling', 'inverted': False},  # Deflecting credit
    }

    NEGATIVE_FACTORS = {
        'brag_flag': {'weight': 1.4, 'name': 'Brag Flag', 'inverted': True},  # Strong arrogance signal
        'blame_shift': {'weight': 1.3, 'name': 'Blame Shift', 'inverted': True},  # Avoiding responsibility
        'know_it_all': {'weight': 1.3, 'name': 'Know It All', 'inverted': True},  # Intellectual arrogance
    }
    
    ALL_FACTORS = {**POSITIVE_FACTORS, **NEGATIVE_FACTORS}
    
    # Thresholds for scoring interpretation
    SCORE_THRESHOLDS = {
        'exceptional': 8.5,
        'high': 7.0,
        'moderate': 5.0,
        'low': 3.0,
    }
    
    def __init__(self):
        """Initialize the scoring aggregator."""
        # Cumulative tracking across all questions
        self.question_results = []  # List of per-question results
        self.factor_history = defaultdict(list)  # factor_name -> [scores]
        self.evidence_by_factor = defaultdict(list)  # factor_name -> [evidence spans]
        
        logger.info("ScoringAggregator initialized")
    
    def calculate_humility_score(
        self,
        factor_results: Dict[str, Dict],
        question_number: int = 1,
        question_text: str = ""
    ) -> Dict:
        """
        Calculate humility score for a single question response.
        
        Args:
            factor_results: Dict mapping factor_name -> agent result dict
                           (with 'score', 'confidence', 'justification', 'metadata', 'evidence')
            question_number: Question index (1-5)
            question_text: The question that was asked
            
        Returns:
            Dict with:
                - humility_score: Overall score (0-10)
                - confidence: Confidence in the score
                - factor_scores: Individual factor scores
                - explanation: Detailed explanation
                - statistics: Statistical metrics
                - evidence: Aggregated evidence
        """
        logger.info(f"Calculating humility score for question {question_number}")
        
        # Validate and normalize factor results
        normalized_results = self._normalize_factor_results(factor_results)
        
        # Calculate weighted score
        weighted_score, total_weight, factor_contributions = self._calculate_weighted_average(
            normalized_results
        )
        
        # Calculate confidence-weighted score
        confidence_adjusted_score = self._apply_confidence_weighting(
            normalized_results, weighted_score
        )

        enhanced_score = self._enhance_extremes(
            normalized_results,
            confidence_adjusted_score,
            factor_contributions,
        )
        
        # Aggregate evidence
        aggregated_evidence = self._aggregate_evidence(normalized_results)
        
        # Perform statistical analysis
        stats = self._calculate_statistics(normalized_results)
        
        # Generate explanation
        explanation = self._generate_explanation(
            enhanced_score,
            factor_contributions,
            stats,
            normalized_results
        )
        
        # Build result
        result = {
            'question_number': question_number,
            'question_text': question_text,
            'humility_score': round(enhanced_score, 2),
            'raw_score': round(weighted_score, 2),
            'confidence': round(stats['average_confidence'], 3),
            'factor_scores': {
                name: {
                    'score': round(data['score'], 2),
                    'confidence': round(data['confidence'], 3),
                    'weight': self.ALL_FACTORS[name]['weight'],
                    'contribution': round(factor_contributions.get(name, 0.0), 2),
                    'inverted': self.ALL_FACTORS[name]['inverted']
                }
                for name, data in normalized_results.items()
            },
            'statistics': stats,
            'explanation': explanation,
            'evidence': aggregated_evidence,
            'interpretation': self._interpret_score(enhanced_score),
        }
        
        # Update cumulative tracking
        self._update_cumulative_tracking(result, normalized_results)
        
        logger.info(f"Question {question_number} humility score: {result['humility_score']:.2f}")
        
        return result
    
    def _normalize_factor_results(self, factor_results: Dict[str, Dict]) -> Dict[str, Dict]:
        """Normalize and validate factor results, handling missing factors."""
        normalized = {}
        
        for factor_name, factor_config in self.ALL_FACTORS.items():
            if factor_name in factor_results:
                result = factor_results[factor_name]
                
                # Validate required fields
                score = result.get('score', 5.0)
                confidence = result.get('confidence', 0.5)
                
                # Clamp values
                score = max(0.0, min(10.0, score))
                confidence = max(0.0, min(1.0, confidence))
                
                normalized[factor_name] = {
                    'score': score,
                    'confidence': confidence,
                    'justification': result.get('justification', ''),
                    'metadata': result.get('metadata', {}),
                    'evidence': result.get('evidence', []),
                }
            else:
                # Missing factor - use neutral score with low confidence
                logger.warning(f"Missing factor: {factor_name}, using neutral score")
                normalized[factor_name] = {
                    'score': 5.0,
                    'confidence': 0.0,
                    'justification': f'Factor {factor_name} not analyzed',
                    'metadata': {'missing': True},
                    'evidence': [],
                }
        
        return normalized
    
    def _calculate_weighted_average(
        self,
        normalized_results: Dict[str, Dict]
    ) -> Tuple[float, float, Dict[str, float]]:
        """
        Calculate weighted average score, handling inverted factors correctly.

        For DETECTION factors (inverted=True): High score = detected negative behavior = LOW humility
        These need to be inverted: humility_contribution = 10.0 - detection_score

        For POSITIVE factors (inverted=False): High score = positive behavior = HIGH humility
        These are used as-is.

        Returns:
            (weighted_score, total_weight, factor_contributions)
        """
        total_score = 0.0
        total_weight = 0.0
        factor_contributions = {}

        logger.debug("=" * 80)
        logger.debug("SCORE AGGREGATION - WEIGHTED AVERAGE CALCULATION")
        logger.debug("=" * 80)

        for factor_name, result in normalized_results.items():
            factor_config = self.ALL_FACTORS[factor_name]
            weight = factor_config['weight']
            raw_score = result['score']
            confidence = result['confidence']
            is_inverted = factor_config['inverted']

            # CRITICAL FIX: Invert detection factors for humility scoring
            # Detection factors: high score = bad behavior = low humility
            # So we need: humility_score = 10.0 - detection_score
            if is_inverted:
                humility_score = 10.0 - raw_score
                logger.debug(f"  {factor_name}: {raw_score:.2f} (DETECTION) → {humility_score:.2f} (INVERTED for humility)")
            else:
                humility_score = raw_score
                logger.debug(f"  {factor_name}: {raw_score:.2f} (POSITIVE, no inversion)")

            # Weight by both factor weight and confidence
            # CRITICAL FIX: Exclude factors with very low confidence (< 0.3) to avoid neutral scores dragging down
            if confidence < 0.3:
                effective_weight = 0.0  # Don't include unanalyzed factors
                logger.debug(f"    Skipping {factor_name} due to low confidence ({confidence:.2f})")
            else:
                effective_weight = weight * max(confidence, 0.3)  # Min 30% weight for analyzed factors

            contribution = humility_score * effective_weight
            total_score += contribution
            total_weight += effective_weight

            factor_contributions[factor_name] = humility_score

        weighted_score = total_score / total_weight if total_weight > 0 else 5.0

        logger.debug(f"\nWeighted humility score: {weighted_score:.2f}")
        logger.debug("=" * 80)

        return weighted_score, total_weight, factor_contributions
    
    def _apply_confidence_weighting(
        self,
        normalized_results: Dict[str, Dict],
        base_score: float
    ) -> float:
        """
        Apply MINIMAL confidence adjustment - preserve score spread.

        CRITICAL FIX: Previous version was crushing all scores toward 5.0!
        Now only applies gentle adjustment for very low confidence (<0.4).

        Confidence is already baked into weighted average via effective_weight.
        We don't need to pull scores toward neutral - that destroys differentiation.
        """
        confidences = [r['confidence'] for r in normalized_results.values()]
        avg_confidence = statistics.mean(confidences) if confidences else 0.5

        logger.debug(f"Average confidence: {avg_confidence:.2f}")

        # Only pull toward neutral if confidence is VERY low (<0.4)
        # Even then, only pull slightly (max 15% toward 5.0)
        if avg_confidence < 0.4:
            # Low confidence: gentle pull toward neutral
            pull_strength = (0.4 - avg_confidence) / 0.4  # 0.0 to 1.0
            pull_factor = pull_strength * 0.15  # Max 15% pull
            adjusted_score = base_score * (1 - pull_factor) + 5.0 * pull_factor
            logger.debug(f"Low confidence adjustment: {base_score:.2f} → {adjusted_score:.2f} (pulled {pull_factor*100:.1f}% toward 5.0)")
        else:
            # Normal/high confidence: no adjustment - preserve score spread!
            adjusted_score = base_score
            logger.debug(f"No confidence adjustment needed (confidence >= 0.4)")

        return adjusted_score

    def _enhance_extremes(
        self,
        normalized_results: Dict[str, Dict],
        base_score: float,
        factor_contributions: Dict[str, float],
    ) -> float:
        """Preserve score differentiation when multiple factors align."""

        humility_scores: List[float] = []
        for factor_name, result in normalized_results.items():
            if factor_name in factor_contributions:
                humility_scores.append(factor_contributions[factor_name])
            else:
                if self.ALL_FACTORS[factor_name]['inverted']:
                    humility_scores.append(10.0 - result['score'])
                else:
                    humility_scores.append(result['score'])

        # BOOST LOGIC: Preserve excellent scores when multiple factors align
        # Collect humility scores (already calculated in factor_contributions)

        # Count high scores - LOWERED threshold to 7.5 to catch more excellent cases
        very_high_scores = [s for s in humility_scores if s >= 9.0]
        high_scores = [s for s in humility_scores if s >= 7.5]  # Lowered from 8.0
        medium_scores = [s for s in humility_scores if s >= 6.5]  # NEW: Medium tier for Good category

        adjusted_score = base_score

        # Apply boost based on number of excellent factors
        if len(very_high_scores) >= 2:
            # Multiple exceptional factors (9.0+) - strong boost
            avg_high = sum(very_high_scores) / len(very_high_scores)
            boost = 1.8 + (avg_high - 9.0) * 0.4  # 1.8 to 2.2
            adjusted_score = min(10.0, base_score + boost)

        elif len(high_scores) >= 3:
            # 3+ good factors (7.5+) - good boost
            avg_high = sum(high_scores) / len(high_scores)
            boost = 1.3 + (avg_high - 7.5) * 0.3  # 1.3 to 1.9
            adjusted_score = min(10.0, base_score + boost)

        elif len(high_scores) >= 2:
            # 2 good factors (7.5+) - moderate boost
            avg_high = sum(high_scores) / len(high_scores)
            boost = 1.0 + (avg_high - 7.5) * 0.2  # 1.0 to 1.5
            adjusted_score = min(10.0, base_score + boost)

        elif len(medium_scores) >= 3:
            # 3+ medium factors (6.5+) - small boost for Good category
            avg_medium = sum(medium_scores) / len(medium_scores)
            boost = 0.5 + (avg_medium - 6.5) * 0.3  # 0.5 to 0.8
            adjusted_score = min(10.0, base_score + boost)

        # PENALTY LOGIC: Penalize terrible answers more aggressively
        low_scores = [s for s in humility_scores if s <= 3.0]  # Terrible indicators
        very_low_scores = [s for s in humility_scores if s <= 2.0]  # Extreme terrible

        if len(very_low_scores) >= 2:
            # Multiple extreme terrible signals (2+ factors ≤ 2.0)
            avg_low = sum(very_low_scores) / len(very_low_scores)
            penalty = 1.5 + (3.0 - avg_low) * 0.3  # 1.5 to 2.4
            adjusted_score = max(1.0, adjusted_score - penalty)  # Floor at 1.0, not 0.0
            logger.info(f"[aggregator] TERRIBLE PENALTY: {len(very_low_scores)} extreme terrible signals (avg={avg_low:.2f}) → penalty={penalty:.2f}")
        elif len(low_scores) >= 3:
            # 3+ terrible signals (factors ≤ 3.0)
            avg_low = sum(low_scores) / len(low_scores)
            penalty = 1.0 + (3.0 - avg_low) * 0.2  # 1.0 to 1.6
            adjusted_score = max(1.0, adjusted_score - penalty)  # Floor at 1.0, not 0.0
            logger.info(f"[aggregator] TERRIBLE PENALTY: {len(low_scores)} terrible signals (avg={avg_low:.2f}) → penalty={penalty:.2f}")
        elif len(low_scores) >= 2:
            # 2 terrible signals
            penalty = 0.6
            adjusted_score = max(1.0, adjusted_score - penalty)  # Floor at 1.0, not 0.0
            logger.info(f"[aggregator] TERRIBLE PENALTY: {len(low_scores)} terrible signals → penalty={penalty:.2f}")

        return adjusted_score
    
    def _calculate_statistics(self, normalized_results: Dict[str, Dict]) -> Dict:
        """Calculate statistical metrics for the scores."""
        scores = [r['score'] for r in normalized_results.values()]
        confidences = [r['confidence'] for r in normalized_results.values()]
        
        # Basic statistics
        mean_score = statistics.mean(scores)
        median_score = statistics.median(scores)
        std_dev = statistics.stdev(scores) if len(scores) > 1 else 0.0
        
        # Confidence metrics
        avg_confidence = statistics.mean(confidences)
        min_confidence = min(confidences)
        max_confidence = max(confidences)
        
        # Outlier detection (scores > 2 std devs from mean)
        outliers = []
        if std_dev > 0:
            for factor_name, result in normalized_results.items():
                z_score = abs((result['score'] - mean_score) / std_dev)
                if z_score > 2.0:
                    outliers.append({
                        'factor': factor_name,
                        'score': result['score'],
                        'z_score': z_score,
                        'direction': 'high' if result['score'] > mean_score else 'low'
                    })
        
        # Confidence interval (95%)
        if len(scores) > 1:
            margin_of_error = 1.96 * (std_dev / math.sqrt(len(scores)))
            ci_lower = mean_score - margin_of_error
            ci_upper = mean_score + margin_of_error
        else:
            ci_lower = ci_upper = mean_score
        
        # Consistency score (inverse of coefficient of variation)
        consistency = 1.0 - (std_dev / 10.0) if std_dev < 10.0 else 0.0
        
        return {
            'mean_score': mean_score,
            'median_score': median_score,
            'std_dev': std_dev,
            'average_confidence': avg_confidence,
            'min_confidence': min_confidence,
            'max_confidence': max_confidence,
            'outliers': outliers,
            'confidence_interval': {
                'lower': ci_lower,
                'upper': ci_upper,
                'margin': margin_of_error if len(scores) > 1 else 0.0
            },
            'consistency': consistency,
            'num_factors': len(scores),
            'num_missing': sum(1 for r in normalized_results.values() if r['metadata'].get('missing', False))
        }
    
    def _aggregate_evidence(self, normalized_results: Dict[str, Dict]) -> Dict[str, List[Dict]]:
        """
        Aggregate and rank evidence from all factors.
        
        Returns evidence organized by factor with relevance scoring.
        """
        evidence_by_factor = {}
        all_evidence = []
        
        for factor_name, result in normalized_results.items():
            evidence_list = result.get('evidence', [])

            if evidence_list:
                # Add factor context to each evidence
                factor_evidence = []
                for idx, evidence_item in enumerate(evidence_list):
                    # Handle both string and dict evidence formats
                    if isinstance(evidence_item, dict):
                        evidence_text = evidence_item.get('text', str(evidence_item))
                    else:
                        evidence_text = str(evidence_item)

                    evidence_entry = {
                        'text': evidence_text,
                        'factor': factor_name,
                        'factor_display': self.ALL_FACTORS[factor_name]['name'],
                        'score': result['score'],
                        'confidence': result['confidence'],
                        'relevance': self._calculate_evidence_relevance(
                            evidence_text, result['score'], result['confidence']
                        ),
                        'index': idx
                    }
                    factor_evidence.append(evidence_entry)
                    all_evidence.append(evidence_entry)
                
                evidence_by_factor[factor_name] = factor_evidence
        
        # Deduplicate similar evidence (simple substring check)
        deduped_evidence = self._deduplicate_evidence(all_evidence)
        
        # Rank by relevance
        ranked_evidence = sorted(deduped_evidence, key=lambda x: x['relevance'], reverse=True)
        
        return {
            'by_factor': evidence_by_factor,
            'all_evidence': ranked_evidence[:20],  # Top 20 most relevant
            'total_count': len(all_evidence),
            'deduped_count': len(deduped_evidence)
        }
    
    def _calculate_evidence_relevance(self, text: str, score: float, confidence: float) -> float:
        """Calculate relevance score for evidence (0-1)."""
        # Relevance based on:
        # 1. Confidence (40%)
        # 2. Text length (longer = more detailed) (30%)
        # 3. Score extremity (deviation from 5.0) (30%)
        
        confidence_score = confidence * 0.4
        
        # Text length score (prefer 50-200 chars)
        text_len = len(text)
        if 50 <= text_len <= 200:
            length_score = 0.3
        elif text_len < 50:
            length_score = (text_len / 50) * 0.3
        else:
            length_score = (200 / text_len) * 0.3 if text_len < 400 else 0.1
        
        # Score extremity (how far from neutral)
        extremity = abs(score - 5.0) / 5.0
        extremity_score = extremity * 0.3
        
        return confidence_score + length_score + extremity_score
    
    def _deduplicate_evidence(self, evidence_list: List[Dict]) -> List[Dict]:
        """Remove duplicate or highly similar evidence."""
        deduped = []
        seen_texts = set()
        
        for evidence in evidence_list:
            text = evidence['text'].lower().strip()
            
            # Check for exact duplicates
            if text in seen_texts:
                continue
            
            # Check for substantial overlap (>80% substring match)
            is_duplicate = False
            for seen_text in seen_texts:
                if len(text) > 20 and len(seen_text) > 20:
                    if text in seen_text or seen_text in text:
                        # Substantial overlap
                        overlap = min(len(text), len(seen_text)) / max(len(text), len(seen_text))
                        if overlap > 0.8:
                            is_duplicate = True
                            break
            
            if not is_duplicate:
                deduped.append(evidence)
                seen_texts.add(text)
        
        return deduped
    
    def _generate_explanation(
        self,
        final_score: float,
        factor_contributions: Dict[str, float],
        stats: Dict,
        normalized_results: Dict[str, Dict]
    ) -> str:
        """Generate detailed explanation of the scoring."""
        explanation_parts = []
        
        # Overall score interpretation
        interpretation = self._interpret_score(final_score)
        explanation_parts.append(f"Overall Humility Score: {final_score:.2f}/10 ({interpretation})")
        
        # Confidence note
        if stats['average_confidence'] < 0.5:
            explanation_parts.append(
                f"\nNote: Moderate confidence ({stats['average_confidence']:.2%}) - "
                f"score may be less reliable."
            )
        
        # Factor breakdown
        explanation_parts.append("\n\nFactor Contributions:")
        
        # Sort by contribution (score * weight)
        sorted_factors = sorted(
            factor_contributions.items(),
            key=lambda x: abs(x[1] - 5.0) * self.ALL_FACTORS[x[0]]['weight'],
            reverse=True
        )
        
        for factor_name, contribution in sorted_factors:
            config = self.ALL_FACTORS[factor_name]
            result = normalized_results[factor_name]
            
            score = result['score']
            confidence = result['confidence']
            weight = config['weight']
            
            # Skip missing factors
            if result['metadata'].get('missing'):
                continue
            
            # Determine impact
            if score >= 7.5:
                impact = "Strong positive"
            elif score >= 6.0:
                impact = "Positive"
            elif score >= 4.0:
                impact = "Neutral"
            elif score >= 2.5:
                impact = "Negative"
            else:
                impact = "Strong negative"
            
            # Inverted factors
            if config['inverted']:
                impact_note = f"(inverted: high score = humble, low score = {config['name'].lower()})"
            else:
                impact_note = ""
            
            explanation_parts.append(
                f"  • {config['name']}: {score:.1f}/10 (weight: {weight:.1f}, "
                f"confidence: {confidence:.0%}) - {impact} {impact_note}"
            )
        
        # Consistency analysis
        explanation_parts.append(f"\n\nConsistency: {stats['consistency']:.0%}")
        if stats['std_dev'] > 2.5:
            explanation_parts.append(
                "  Note: High variability across factors suggests mixed humility signals."
            )
        elif stats['std_dev'] < 1.0:
            explanation_parts.append(
                "  Note: Consistent scores across factors indicate reliable assessment."
            )
        
        # Outliers
        if stats['outliers']:
            explanation_parts.append("\n\nNotable Outliers:")
            for outlier in stats['outliers']:
                explanation_parts.append(
                    f"  • {self.ALL_FACTORS[outlier['factor']]['name']}: "
                    f"{outlier['score']:.1f} ({outlier['direction']} outlier, "
                    f"z-score: {outlier['z_score']:.2f})"
                )
        
        # Recommendations based on score
        explanation_parts.append("\n\nKey Insights:")
        explanation_parts.extend(self._generate_recommendations(normalized_results, final_score))
        
        return '\n'.join(explanation_parts)
    
    def _interpret_score(self, score: float) -> str:
        """Interpret numerical score into category."""
        if score >= self.SCORE_THRESHOLDS['exceptional']:
            return "Exceptional Humility"
        elif score >= self.SCORE_THRESHOLDS['high']:
            return "High Humility"
        elif score >= self.SCORE_THRESHOLDS['moderate']:
            return "Moderate Humility"
        elif score >= self.SCORE_THRESHOLDS['low']:
            return "Low Humility"
        else:
            return "Very Low Humility"
    
    def _generate_recommendations(
        self,
        normalized_results: Dict[str, Dict],
        final_score: float
    ) -> List[str]:
        """Generate recommendations based on factor scores."""
        recommendations = []
        
        # Find strongest and weakest factors
        factor_scores = [
            (name, result['score'], self.ALL_FACTORS[name]['name'])
            for name, result in normalized_results.items()
            if not result['metadata'].get('missing')
        ]
        
        factor_scores_sorted = sorted(factor_scores, key=lambda x: x[1])
        
        # Weakest factors (lowest scores)
        weakest = factor_scores_sorted[:2]
        for factor_name, score, display_name in weakest:
            if score < 5.0:
                recommendations.append(
                    f"  • {display_name} scored low ({score:.1f}) - consider improving in this area"
                )
        
        # Strongest factors
        strongest = factor_scores_sorted[-2:]
        for factor_name, score, display_name in strongest:
            if score >= 7.0:
                recommendations.append(
                    f"  • {display_name} is a strength ({score:.1f}) - continue demonstrating this"
                )
        
        # Overall recommendation
        if final_score < 5.0:
            recommendations.append(
                "  • Focus on demonstrating more humility through admitting mistakes, "
                "sharing credit, and being open to feedback"
            )
        elif final_score >= 8.0:
            recommendations.append(
                "  • Strong humility demonstrated - maintain this balanced approach"
            )
        
        return recommendations if recommendations else ["  • Balanced humility profile"]
    
    def _update_cumulative_tracking(
        self,
        question_result: Dict,
        normalized_results: Dict[str, Dict]
    ):
        """Update cumulative tracking across questions."""
        # Store question result
        self.question_results.append(question_result)
        
        # Update factor history
        for factor_name, result in normalized_results.items():
            if not result['metadata'].get('missing'):
                self.factor_history[factor_name].append(result['score'])
        
        # Store evidence
        for factor_name, result in normalized_results.items():
            for evidence in result.get('evidence', []):
                self.evidence_by_factor[factor_name].append({
                    'text': evidence,
                    'question': question_result['question_number'],
                    'score': result['score']
                })
    
    def get_cumulative_analysis(self) -> Dict:
        """
        Get cumulative analysis across all questions answered so far.
        
        Returns comprehensive statistics and trends.
        """
        if not self.question_results:
            return {
                'error': 'No questions analyzed yet',
                'num_questions': 0
            }
        
        num_questions = len(self.question_results)
        
        # Overall humility score (average across questions)
        overall_scores = [q['humility_score'] for q in self.question_results]
        overall_humility = statistics.mean(overall_scores)
        
        # Factor averages
        factor_averages = {}
        factor_trends = {}
        for factor_name, scores in self.factor_history.items():
            if scores:
                factor_averages[factor_name] = {
                    'mean': statistics.mean(scores),
                    'median': statistics.median(scores),
                    'std_dev': statistics.stdev(scores) if len(scores) > 1 else 0.0,
                    'min': min(scores),
                    'max': max(scores),
                    'count': len(scores),
                    'trend': self._calculate_trend(scores)
                }
        
        # Identify strongest/weakest factors
        sorted_factors = sorted(
            factor_averages.items(),
            key=lambda x: x[1]['mean'],
            reverse=True
        )
        
        strongest_factors = sorted_factors[:3] if sorted_factors else []
        weakest_factors = sorted_factors[-3:] if sorted_factors else []
        
        # Score trend over questions
        score_trend = self._calculate_trend(overall_scores)
        
        # Consistency across questions
        overall_consistency = 1.0 - (statistics.stdev(overall_scores) / 10.0) if len(overall_scores) > 1 else 1.0
        
        return {
            'num_questions': num_questions,
            'overall_humility_score': round(overall_humility, 2),
            'score_range': {
                'min': round(min(overall_scores), 2),
                'max': round(max(overall_scores), 2),
                'std_dev': round(statistics.stdev(overall_scores), 2) if len(overall_scores) > 1 else 0.0
            },
            'score_trend': score_trend,
            'consistency': round(overall_consistency, 3),
            'factor_averages': {
                name: {
                    'mean': round(data['mean'], 2),
                    'std_dev': round(data['std_dev'], 2),
                    'trend': data['trend']
                }
                for name, data in factor_averages.items()
            },
            'strongest_factors': [
                {
                    'name': self.ALL_FACTORS[name]['name'],
                    'factor_key': name,
                    'mean_score': round(data['mean'], 2)
                }
                for name, data in strongest_factors
            ],
            'weakest_factors': [
                {
                    'name': self.ALL_FACTORS[name]['name'],
                    'factor_key': name,
                    'mean_score': round(data['mean'], 2)
                }
                for name, data in weakest_factors
            ],
            'interpretation': self._interpret_score(overall_humility),
            'question_scores': overall_scores
        }
    
    def _calculate_trend(self, scores: List[float]) -> str:
        """Calculate trend direction from score sequence."""
        if len(scores) < 2:
            return "stable"
        
        # Simple linear trend
        first_half = statistics.mean(scores[:len(scores)//2])
        second_half = statistics.mean(scores[len(scores)//2:])
        
        diff = second_half - first_half
        
        if abs(diff) < 0.5:
            return "stable"
        elif diff > 0:
            return "improving"
        else:
            return "declining"
    
    def reset(self):
        """Reset cumulative tracking (for new interview session)."""
        self.question_results = []
        self.factor_history = defaultdict(list)
        self.evidence_by_factor = defaultdict(list)
        logger.info("ScoringAggregator reset")
