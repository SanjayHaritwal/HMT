#!/usr/bin/env python3
"""Quick test to verify medium boost tier is working correctly."""

import sys
sys.path.insert(0, '/home/sanjay/Documents/ahp/shake/ahp-humility')

from backend.core.scoring.aggregator import ScoringAggregator

def test_medium_boost():
    """Test that medium boost tier (6.5-7.4 scores) provides appropriate boost."""
    aggregator = ScoringAggregator()

    # Simulate "Good" category test case with factors in 6.5-7.4 range
    # This should trigger medium boost (3+ medium scores) WITHOUT triggering high boost (need <2 at 7.5+)
    factor_results = {
        'admit_mistake': {'score': 7.0, 'confidence': 0.80, 'justification': 'Good', 'metadata': {}, 'evidence': []},
        'learner_mindset': {'score': 7.2, 'confidence': 0.85, 'justification': 'Good', 'metadata': {}, 'evidence': []},
        'share_credit': {'score': 6.8, 'confidence': 0.75, 'justification': 'Good', 'metadata': {}, 'evidence': []},
        'feedback_acceptance': {'score': 6.5, 'confidence': 0.70, 'justification': 'Above avg', 'metadata': {}, 'evidence': []},
        'support_growth': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},
        'praise_handling': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},
        'mind_change': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},
        'brag_flag': {'score': 3.0, 'confidence': 0.75, 'justification': 'Low bragging', 'metadata': {}, 'evidence': []},  # Inverted: 7.0 humility
        'blame_shift': {'score': 2.8, 'confidence': 0.80, 'justification': 'Low blame', 'metadata': {}, 'evidence': []},  # Inverted: 7.2 humility
        'know_it_all': {'score': 3.2, 'confidence': 0.75, 'justification': 'Low know-it-all', 'metadata': {}, 'evidence': []},  # Inverted: 6.8 humility
    }

    result = aggregator.calculate_humility_score(factor_results, question_number=1, question_text="Test")

    print("\n" + "="*80)
    print("TEST: Medium Boost Tier (Good Category)")
    print("="*80)
    print(f"\nFactor Scores (humility scores):")
    print(f"  admit_mistake:        7.0")
    print(f"  learner_mindset:      7.2")
    print(f"  share_credit:         6.8")
    print(f"  feedback_acceptance:  6.5")
    print(f"  support_growth:       5.0")
    print(f"  praise_handling:      5.0")
    print(f"  mind_change:          5.0")
    print(f"  brag_flag (inv):      7.0  (raw: 3.0)")
    print(f"  blame_shift (inv):    7.2  (raw: 2.8)")
    print(f"  know_it_all (inv):    6.8  (raw: 3.2)")

    print(f"\nMedium scores (6.5+): {len([s for s in [7.0, 7.2, 6.8, 6.5, 7.0, 7.2, 6.8] if s >= 6.5])} factors")
    print(f"High scores (7.5+):   {len([s for s in [7.0, 7.2, 6.8, 6.5, 7.0, 7.2, 6.8] if s >= 7.5])} factors (should be < 2 for medium boost)")

    print(f"\nResults:")
    print(f"  Raw Score:       {result['raw_score']:.2f}")
    print(f"  Final Score:     {result['humility_score']:.2f}")
    print(f"  Boost Applied:   {result['humility_score'] - result['raw_score']:.2f}")
    print(f"  Confidence:      {result['confidence']:.2f}")

    # Expected: Should get medium boost (0.5-0.8) since we have 7 medium scores
    boost = result['humility_score'] - result['raw_score']
    expected_range = (0.5, 0.8)

    print(f"\n✓ Medium boost tier working!" if expected_range[0] <= boost <= expected_range[1] + 0.2 else f"\n✗ Unexpected boost: {boost:.2f}")

    # Test without medium boost (only 2 medium scores - should not trigger)
    print("\n" + "="*80)
    print("TEST: No Medium Boost (only 2 medium scores)")
    print("="*80)

    factor_results_no_boost = {
        'admit_mistake': {'score': 6.5, 'confidence': 0.75, 'justification': 'Above avg', 'metadata': {}, 'evidence': []},
        'learner_mindset': {'score': 6.8, 'confidence': 0.80, 'justification': 'Good', 'metadata': {}, 'evidence': []},
        'share_credit': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},
        'feedback_acceptance': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},
        'support_growth': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},
        'praise_handling': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},
        'mind_change': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},
        'brag_flag': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},  # Inverted: 5.0
        'blame_shift': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},  # Inverted: 5.0
        'know_it_all': {'score': 5.0, 'confidence': 0.50, 'justification': 'Neutral', 'metadata': {}, 'evidence': []},  # Inverted: 5.0
    }

    result2 = aggregator.calculate_humility_score(factor_results_no_boost, question_number=2, question_text="Test 2")

    print(f"\nMedium scores (6.5+): 2 factors")
    print(f"\nResults:")
    print(f"  Raw Score:       {result2['raw_score']:.2f}")
    print(f"  Final Score:     {result2['humility_score']:.2f}")
    print(f"  Boost Applied:   {result2['humility_score'] - result2['raw_score']:.2f}")

    boost2 = result2['humility_score'] - result2['raw_score']
    print(f"\n✓ No boost applied (as expected)" if boost2 < 0.1 else f"\n✗ Unexpected boost: {boost2:.2f}")

    print("\n" + "="*80)

if __name__ == '__main__':
    test_medium_boost()
