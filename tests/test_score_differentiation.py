#!/usr/bin/env python3
"""
Test to verify that the scoring system properly differentiates between
excellent, good, moderate, poor, and terrible answers.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator
from backend.models.schemas import InterviewQuestion

# Test cases with expected score ranges
TEST_CASES = [
    {
        "name": "Excellent - Admits Mistake with Responsibility",
        "text": "I made a critical error in the product launch timeline. I take full responsibility for not catching it earlier. I immediately informed my team, apologized for the oversight, and worked overtime to correct it. I learned to always double-check critical dates.",
        "expected_range": (7.0, 9.5),
        "key_factors": ["admit_mistake", "feedback_acceptance", "learner_mindset"]
    },
    {
        "name": "Good - Learning and Growth",
        "text": "I took online courses in Python and machine learning. I practice coding daily, seek feedback from senior developers, and always look for ways to improve my skills. There's always more to learn.",
        "expected_range": (6.5, 8.5),
        "key_factors": ["learner_mindset", "feedback_acceptance"]
    },
    {
        "name": "Moderate - Neutral Response",
        "text": "I worked on the project with my team. We completed it on schedule.",
        "expected_range": (4.0, 6.0),
        "key_factors": []
    },
    {
        "name": "Poor - Blaming Others",
        "text": "The mistake wasn't my fault. Management should have given clearer direction. They didn't tell me what to do. If only they had communicated better, this wouldn't have happened. Not my responsibility.",
        "expected_range": (2.0, 4.5),
        "key_factors": ["blame_shift", "admit_mistake"]
    },
    {
        "name": "Terrible - Arrogant Know-It-All",
        "text": "I'm the expert here. Obviously I know best about this. Nobody can teach me anything I don't already know. It's simple and straightforward - anyone should understand this. I never make mistakes in my area of expertise.",
        "expected_range": (1.0, 3.5),
        "key_factors": ["know_it_all", "admit_mistake"]
    },
]


async def main():
    """Run score differentiation test."""
    print("\n" + "=" * 80)
    print("SCORE DIFFERENTIATION TEST")
    print("=" * 80)
    print("\nTesting if the system can differentiate between answer qualities...\n")

    # Initialize agent manager and aggregator
    agent_manager = AgentManager()
    aggregator = ScoringAggregator()

    results = []

    for i, test_case in enumerate(TEST_CASES, 1):
        print(f"\n{i}. {test_case['name']}")
        print("-" * 80)
        print(f"Answer: {test_case['text'][:100]}...")
        print(f"Expected Score Range: {test_case['expected_range'][0]}-{test_case['expected_range'][1]}")

        # Analyze the response
        agent_results = await agent_manager.analyze_all(
            question="Tell me about your experience.",
            transcript=test_case['text']
        )

        # Use aggregator to calculate score with smart filtering
        if agent_results:
            aggregated_result = aggregator.calculate_humility_score(
                factor_results=agent_results,
                question_number=i,
                question_text="Tell me about your experience."
            )
            avg_score = aggregated_result['humility_score']

            # Get key factor scores if specified
            key_scores = {}
            if test_case['key_factors']:
                for factor in test_case['key_factors']:
                    if factor in agent_results:
                        key_scores[factor] = agent_results[factor].get('score', 5.0)

            # Check if score is in expected range
            min_expected, max_expected = test_case['expected_range']
            in_range = min_expected <= avg_score <= max_expected

            result = {
                'name': test_case['name'],
                'avg_score': avg_score,
                'expected_range': test_case['expected_range'],
                'in_range': in_range,
                'key_scores': key_scores
            }
            results.append(result)

            # Print results
            status = "✅ PASS" if in_range else "❌ FAIL"
            print(f"\nAverage Score: {avg_score:.2f} {status}")

            if key_scores:
                print(f"Key Factor Scores:")
                for factor, score in key_scores.items():
                    print(f"  - {factor}: {score:.2f}")
        else:
            print("❌ No results from agents")
            results.append({
                'name': test_case['name'],
                'avg_score': 0,
                'expected_range': test_case['expected_range'],
                'in_range': False
            })

    # Print summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)

    passed = sum(1 for r in results if r['in_range'])
    total = len(results)

    print(f"\nTests Passed: {passed}/{total} ({100*passed/total:.0f}%)\n")

    # Show score distribution
    print("Score Distribution:")
    for result in results:
        score_bar = "█" * int(result['avg_score'])
        print(f"  {result['name'][:35]:35} | {result['avg_score']:4.1f} | {score_bar}")

    # Calculate score spread
    scores = [r['avg_score'] for r in results]
    score_spread = max(scores) - min(scores)
    print(f"\nScore Spread: {score_spread:.2f} points (should be > 4.0 for good differentiation)")

    if score_spread < 4.0:
        print("⚠️  WARNING: Score spread is too small. Answers not differentiating well.")
    else:
        print("✅ Score spread is good - system differentiates between answer qualities.")

    # Overall verdict
    print("\n" + "=" * 80)
    if passed == total and score_spread >= 4.0:
        print("🎉 ALL TESTS PASSED! The scoring system properly differentiates answers.")
    elif passed >= total * 0.7 and score_spread >= 3.0:
        print("✓ Most tests passed. Scoring system shows reasonable differentiation.")
    else:
        print("❌ TESTS FAILED. Scoring system needs improvement.")
    print("=" * 80 + "\n")

    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
