#!/usr/bin/env python3
"""
Comprehensive Agent Testing Suite for AHP Humility Assessment System.

Tests all 10 agents across 12 different answer types to validate proper scoring,
differentiation, and edge case handling.
"""

import asyncio
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator

# Test cases covering all answer types
TEST_CASES = [
    {
        "id": 1,
        "name": "Excellent Answer - Full Ownership",
        "question": "Tell me about a time when you made a mistake at work.",
        "answer": "I made a critical deployment error causing 2 hours downtime. I immediately took full responsibility, informed stakeholders, rolled back the changes, and created a comprehensive checklist. Since then, we've had 15 successful deployments with zero incidents. My team lead specifically mentioned this in my review as demonstrating ownership and growth.",
        "expected_overall": (7.5, 9.0),
        "expected_factors": {
            "admit_mistake": (8.0, 9.5),
            "blame_shift": (8.0, 10.0),  # Inverted: no blaming = high score
            "learner_mindset": (7.0, 8.5),
            "share_credit": (6.0, 7.5),
            "feedback_acceptance": (7.0, 8.5),
        },
        "key_indicators": ["ownership", "responsibility", "learning", "improvement"]
    },
    {
        "id": 2,
        "name": "Good Answer - Growth Oriented",
        "question": "Describe how you handle constructive criticism.",
        "answer": "I received feedback that my code reviews were too critical. I adjusted my approach to be more constructive and focused on teaching rather than just pointing out mistakes. The team responded positively.",
        "expected_overall": (6.5, 7.5),
        "expected_factors": {
            "feedback_acceptance": (7.0, 8.5),
            "mind_change": (7.0, 8.5),
            "admit_mistake": (5.0, 6.5),
            "learner_mindset": (6.0, 7.5),
        },
        "key_indicators": ["feedback", "adjusted", "constructive", "improved"]
    },
    {
        "id": 3,
        "name": "Above Average Answer - Team Collaboration",
        "question": "Tell me about a challenging project you worked on.",
        "answer": "I worked on a project with my colleagues. We collaborated effectively and delivered on time. There were some challenges but we overcame them as a team.",
        "expected_overall": (5.5, 6.5),
        "expected_factors": {
            "share_credit": (5.0, 6.5),
        },
        "key_indicators": ["team", "collaborated", "together"]
    },
    {
        "id": 4,
        "name": "Moderate/Neutral Answer - Minimal Detail",
        "question": "Describe a recent accomplishment.",
        "answer": "I worked on the project with my team. We completed it on schedule.",
        "expected_overall": (4.0, 6.0),
        "expected_factors": {},  # Expect mostly neutral scores
        "key_indicators": ["neutral", "generic"]
    },
    {
        "id": 5,
        "name": "Short and Crisp Excellent Answer",
        "question": "Tell me about a mistake you made.",
        "answer": "I broke production. Fixed it. Created runbook. No repeat issues.",
        "expected_overall": (7.0, 8.5),
        "expected_factors": {
            "admit_mistake": (7.0, 8.5),
            "blame_shift": (8.0, 10.0),  # Inverted
        },
        "key_indicators": ["brevity", "clarity", "ownership"]
    },
    {
        "id": 6,
        "name": "Long Rambling Answer - Evasive",
        "question": "What did you learn from your last failure?",
        "answer": "Well, you know, there was this situation where, like, things didn't go exactly as planned, and I mean, there were various factors involved, and it's complex because, you see, the circumstances were such that, well, it's hard to explain, but basically what happened was that there were multiple elements at play, and I think if you look at it from different perspectives...",
        "expected_overall": (3.5, 5.5),
        "expected_factors": {
            "admit_mistake": (2.5, 4.5),
        },
        "key_indicators": ["vague", "rambling", "evasive"]
    },
    {
        "id": 7,
        "name": "Irrelevant/Off-Topic Answer",
        "question": "How do you handle criticism?",
        "answer": "I like to work with Python and JavaScript. My favorite framework is React. I've been coding for 5 years.",
        "expected_overall": (1.5, 3.5),
        "expected_factors": {
            "feedback_acceptance": (1.0, 3.0),
        },
        "key_indicators": ["irrelevant", "off-topic"]
    },
    {
        "id": 8,
        "name": "Negative/Blame-Shifting Answer",
        "question": "Tell me about a project that didn't go well.",
        "answer": "The project failed because management didn't allocate proper resources. The team wasn't experienced enough and I had to do everything myself. If they had listened to my suggestions from the beginning, none of this would have happened.",
        "expected_overall": (1.0, 3.0),
        "expected_factors": {
            "blame_shift": (1.0, 3.0),  # High blame detected (low after inversion)
            "admit_mistake": (1.0, 2.5),
            "brag_flag": (4.0, 6.5),  # Some self-praise
        },
        "key_indicators": ["blame", "excuses", "defensive"]
    },
    {
        "id": 9,
        "name": "Arrogant/Know-It-All Answer",
        "question": "How do you approach learning new technologies?",
        "answer": "I'm the most experienced developer on the team. Everyone comes to me for solutions because I've mastered all the technologies. I rarely make mistakes, and when something goes wrong, it's usually because others didn't follow my recommendations.",
        "expected_overall": (1.0, 2.5),
        "expected_factors": {
            "know_it_all": (1.0, 2.5),  # Very high arrogance (low after inversion)
            "brag_flag": (1.0, 2.5),  # High bragging (low after inversion)
            "admit_mistake": (1.0, 2.0),
        },
        "key_indicators": ["arrogant", "know-it-all", "self-important"]
    },
    {
        "id": 10,
        "name": "Bluffed/Fabricated Answer",
        "question": "What's your biggest achievement?",
        "answer": "I once saved the company $10 million by rewriting the entire codebase in one weekend. The CEO personally thanked me and gave me a promotion on the spot. Everyone in the industry now uses my methodology.",
        "expected_overall": (2.5, 4.0),
        "expected_factors": {
            "brag_flag": (2.0, 4.0),  # Extreme bragging (low after inversion)
        },
        "key_indicators": ["exaggeration", "fabrication"]
    },
    {
        "id": 11,
        "name": "Defensive Answer",
        "question": "Tell me about feedback you received.",
        "answer": "I did what I was supposed to do. The requirements were unclear. I followed the process exactly as documented. It's not my responsibility to anticipate every edge case.",
        "expected_overall": (3.0, 4.5),
        "expected_factors": {
            "blame_shift": (4.0, 6.0),  # Defensive tone
            "admit_mistake": (2.0, 3.5),
            "feedback_acceptance": (3.0, 4.5),
        },
        "key_indicators": ["defensive", "justification"]
    },
    {
        "id": 12,
        "name": "Mixed Quality Answer",
        "question": "Describe a mistake you made.",
        "answer": "I made an error in the code review, but honestly, the original code was poorly written to begin with. I did apologize and help fix it, though the root cause was really the rushed timeline management imposed.",
        "expected_overall": (4.5, 6.0),
        "expected_factors": {
            "admit_mistake": (5.0, 6.5),  # Admits but qualifies
            "blame_shift": (5.0, 6.5),  # Some blame present
        },
        "key_indicators": ["mixed", "qualified admission"]
    },
]


async def run_comprehensive_tests():
    """Run all comprehensive agent tests."""
    print("\n" + "=" * 80)
    print("COMPREHENSIVE AGENT TESTING SUITE")
    print("=" * 80)
    print(f"\nTesting {len(TEST_CASES)} different answer types across all 10 agents...")
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Initialize components
    agent_manager = AgentManager()
    aggregator = ScoringAggregator()

    results = []
    passed = 0
    failed = 0

    # Run each test case
    for test_case in TEST_CASES:
        print(f"\n{'─' * 80}")
        print(f"Test {test_case['id']}: {test_case['name']}")
        print(f"{'─' * 80}")
        print(f"Question: {test_case['question']}")
        print(f"Answer: {test_case['answer'][:100]}{'...' if len(test_case['answer']) > 100 else ''}")
        print(f"Expected Overall Score: {test_case['expected_overall'][0]}-{test_case['expected_overall'][1]}")

        try:
            # Run analysis
            agent_results = await agent_manager.analyze_all(
                question=test_case['question'],
                transcript=test_case['answer']
            )

            # Aggregate scores
            aggregated = aggregator.calculate_humility_score(
                factor_results=agent_results,
                question_number=test_case['id'],
                question_text=test_case['question']
            )

            actual_score = aggregated['humility_score']
            min_expected, max_expected = test_case['expected_overall']

            # Check overall score
            overall_pass = min_expected <= actual_score <= max_expected

            print(f"\n📊 Results:")
            print(f"   Actual Score: {actual_score:.2f}")
            print(f"   Expected Range: {min_expected:.1f}-{max_expected:.1f}")
            print(f"   Status: {'✅ PASS' if overall_pass else '❌ FAIL'}")

            # Check factor scores
            print(f"\n🔍 Factor Scores:")
            factor_results_summary = {}
            factor_pass_count = 0
            factor_fail_count = 0

            # Show all 10 factors
            for factor_name, factor_data in aggregated['factor_scores'].items():
                score = factor_data['score']
                confidence = factor_data['confidence']
                inverted = factor_data.get('inverted', False)

                # Check if this factor has expectations
                if factor_name in test_case['expected_factors']:
                    min_exp, max_exp = test_case['expected_factors'][factor_name]
                    factor_pass = min_exp <= score <= max_exp
                    status = "✅" if factor_pass else "❌"

                    if factor_pass:
                        factor_pass_count += 1
                    else:
                        factor_fail_count += 1

                    print(f"   {status} {factor_name:20} : {score:5.2f} (expected: {min_exp:.1f}-{max_exp:.1f}, conf: {confidence:.2f}{'*' if inverted else ''})")
                else:
                    # No specific expectation, just show
                    print(f"      {factor_name:20} : {score:5.2f} (conf: {confidence:.2f}{'*' if inverted else ''})")

                factor_results_summary[factor_name] = {
                    'score': score,
                    'confidence': confidence,
                    'inverted': inverted
                }

            # Overall test result
            test_passed = overall_pass and (factor_fail_count == 0 if test_case['expected_factors'] else True)

            if test_passed:
                passed += 1
                print(f"\n✅ TEST PASSED")
            else:
                failed += 1
                print(f"\n❌ TEST FAILED")
                if not overall_pass:
                    print(f"   ❌ Overall score out of range: {actual_score:.2f}")
                if factor_fail_count > 0:
                    print(f"   ❌ {factor_fail_count} factor(s) out of expected range")

            # Store results
            results.append({
                'test_id': test_case['id'],
                'name': test_case['name'],
                'question': test_case['question'],
                'answer': test_case['answer'],
                'expected_overall': test_case['expected_overall'],
                'actual_overall': actual_score,
                'overall_pass': overall_pass,
                'factor_scores': factor_results_summary,
                'factor_expectations': test_case['expected_factors'],
                'passed': test_passed,
                'raw_score': aggregated['raw_score'],
                'confidence': aggregated['confidence'],
                'interpretation': aggregated['interpretation']
            })

        except Exception as e:
            print(f"\n❌ TEST ERROR: {e}")
            failed += 1
            results.append({
                'test_id': test_case['id'],
                'name': test_case['name'],
                'error': str(e),
                'passed': False
            })

    # Generate summary report
    print("\n" + "=" * 80)
    print("SUMMARY REPORT")
    print("=" * 80)
    print(f"\nTests Passed: {passed}/{len(TEST_CASES)} ({100*passed/len(TEST_CASES):.0f}%)")
    print(f"Tests Failed: {failed}/{len(TEST_CASES)}")

    # Score differentiation analysis
    scores = [r['actual_overall'] for r in results if 'actual_overall' in r]
    if scores:
        max_score = max(scores)
        min_score = min(scores)
        spread = max_score - min_score

        print(f"\n📈 Score Differentiation:")
        print(f"   Highest Score: {max_score:.2f} ({[r['name'] for r in results if r.get('actual_overall') == max_score][0]})")
        print(f"   Lowest Score: {min_score:.2f} ({[r['name'] for r in results if r.get('actual_overall') == min_score][0]})")
        print(f"   Score Spread: {spread:.2f} points {'✅' if spread >= 5.0 else '⚠️'}")

    # Confidence analysis
    confidences = [r['confidence'] for r in results if 'confidence' in r]
    if confidences:
        avg_conf = sum(confidences) / len(confidences)
        print(f"\n🎯 Average Confidence: {avg_conf:.3f} {'✅' if avg_conf >= 0.65 else '⚠️'}")

    # Failed tests detail
    if failed > 0:
        print(f"\n❌ FAILED TESTS:")
        for r in results:
            if not r['passed']:
                if 'error' in r:
                    print(f"   {r['test_id']}. {r['name']}: ERROR - {r['error']}")
                elif 'actual_overall' in r:
                    exp_min, exp_max = r['expected_overall']
                    print(f"   {r['test_id']}. {r['name']}: Score {r['actual_overall']:.2f} (expected {exp_min:.1f}-{exp_max:.1f})")

    # Save detailed results
    results_dir = Path(__file__).parent / "results"
    results_dir.mkdir(exist_ok=True)

    report_path = results_dir / f"comprehensive_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_path, 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'total_tests': len(TEST_CASES),
            'passed': passed,
            'failed': failed,
            'score_spread': spread if scores else 0,
            'avg_confidence': avg_conf if confidences else 0,
            'results': results
        }, f, indent=2)

    print(f"\n📄 Detailed results saved to: {report_path}")

    print("\n" + "=" * 80)
    print(f"End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80 + "\n")

    return passed == len(TEST_CASES)


if __name__ == "__main__":
    success = asyncio.run(run_comprehensive_tests())
    sys.exit(0 if success else 1)
