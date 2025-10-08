#!/usr/bin/env python3
"""Test moderate answer scoring."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator


async def main():
    """Test moderate answer."""
    manager = AgentManager()
    aggregator = ScoringAggregator()

    text = "I worked on the project with my team. We completed it on schedule."

    print("\nAnalyzing MODERATE (neutral) answer...")
    print(f"Text: {text}\n")

    results = await manager.analyze_all('Tell me about a project', text)

    print("=== FACTOR SCORES ===")
    for factor, data in results.items():
        if isinstance(data, dict):
            score = data.get('score', 5.0)
            conf = data.get('confidence', 0.5)
            dist = abs(score - 5.0)
            is_far = dist >= 2.0
            is_very_far = dist >= 3.0
            has_conf = conf >= 0.65
            strong = (is_far and has_conf) or is_very_far
            marker = "✓" if strong else "🔇"
            print(f"{marker} {factor:20} | Score: {score:5.2f} | Conf: {conf:4.2f} | Dist: {dist:4.2f}")

    # Aggregate
    agg = aggregator.calculate_humility_score(results, 1, "Test")
    print(f"\n=== AGGREGATED RESULT ===")
    print(f"Raw score: {agg['raw_score']:.2f}")
    print(f"Final score: {agg['humility_score']:.2f}")
    print(f"Interpretation: {agg['interpretation']}")


if __name__ == "__main__":
    asyncio.run(main())
