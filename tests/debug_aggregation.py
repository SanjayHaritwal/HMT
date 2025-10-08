#!/usr/bin/env python3
"""
Debug script to see aggregation logic in action.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.orchestration.agent_manager import AgentManager


async def main():
    """Run debug test."""
    print("\n" + "=" * 80)
    print("AGGREGATION DEBUG")
    print("=" * 80)

    # Initialize agent manager
    agent_manager = AgentManager()

    # Test case: Terrible - Arrogant Know-It-All
    text = "I'm the expert here. Obviously I know best about this. Nobody can teach me anything I don't already know. It's simple and straightforward - anyone should understand this. I never make mistakes in my area of expertise."

    print(f"\nTesting: {text[:80]}...")

    # Analyze the response
    agent_results = await agent_manager.analyze_all(
        question="Tell me about your experience.",
        transcript=text
    )

    # Print detailed factor results
    print("\n" + "-" * 80)
    print("INDIVIDUAL FACTOR SCORES:")
    print("-" * 80)
    for factor_name, result in agent_results.items():
        if isinstance(result, dict):
            score = result.get('score', 5.0)
            confidence = result.get('confidence', 0.5)
            # Match the actual filtering logic
            distance_from_neutral = abs(score - 5.0)
            is_far_from_neutral = distance_from_neutral >= 2.0
            is_high_confidence = confidence >= 0.75
            is_strong_signal = is_far_from_neutral or is_high_confidence
            is_noise = not is_strong_signal
            noise_marker = "🔇 FILTERED" if is_noise else "✓ STRONG"
            print(f"{factor_name:20} | Score: {score:4.2f} | Conf: {confidence:4.2f} | {noise_marker}")

    # Calculate what the average would be
    scores = [result.get('score', 5.0) for result in agent_results.values() if isinstance(result, dict)]
    avg_all = sum(scores) / len(scores) if scores else 5.0

    # Calculate filtered average using the actual logic
    filtered_scores = []
    for result in agent_results.values():
        if isinstance(result, dict):
            score = result.get('score', 5.0)
            confidence = result.get('confidence', 0.5)
            distance_from_neutral = abs(score - 5.0)
            is_far_from_neutral = distance_from_neutral >= 2.0
            is_high_confidence = confidence >= 0.75
            is_strong_signal = is_far_from_neutral or is_high_confidence
            if is_strong_signal:
                filtered_scores.append(score)

    avg_filtered = sum(filtered_scores) / len(filtered_scores) if filtered_scores else 5.0

    # Count strong positive factors for boost
    strong_positive = sum(1 for s in filtered_scores if s > 7.0)
    boost = 0.5 if strong_positive >= 5 else (0.3 if strong_positive >= 3 else (0.15 if strong_positive >= 2 else 0.0))

    print(f"\nFiltered scores: {[f'{s:.2f}' for s in filtered_scores]}")
    print(f"Strong positive factors (>7.0): {strong_positive}")
    print(f"Multi-factor boost: +{boost:.2f}")

    print("\n" + "-" * 80)
    print(f"Average (all factors):      {avg_all:.2f}")
    print(f"Average (filtered):         {avg_filtered:.2f}")
    print(f"Final score (with boost):   {avg_filtered + boost:.2f}")
    print(f"Number of factors:          {len(scores)}")
    print(f"Number after filtering:     {len(filtered_scores)}")
    print(f"Number filtered out:        {len(scores) - len(filtered_scores)}")
    print("-" * 80)


if __name__ == "__main__":
    asyncio.run(main())
