#!/usr/bin/env python3
"""Test excellent answer scoring."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator


async def main():
    """Test excellent answer."""
    manager = AgentManager()
    aggregator = ScoringAggregator()

    text = "I made a critical error in the product launch timeline. I take full responsibility for not catching it earlier. I immediately informed my team, apologized for the oversight, and worked overtime to correct it. I learned to always double-check critical dates."

    print("\nAnalyzing EXCELLENT answer...")
    print(f"Text: {text[:100]}...\n")

    results = await manager.analyze_all('Tell me about a mistake', text)

    print("=== FACTOR SCORES ===")
    for factor, data in results.items():
        if isinstance(data, dict):
            score = data.get('score', 5.0)
            conf = data.get('confidence', 0.5)
            dist = abs(score - 5.0)
            strong = (dist >= 2.0) or (conf >= 0.75)
            marker = "✓" if strong else "🔇"
            print(f"{marker} {factor:20} | Score: {score:5.2f} | Conf: {conf:4.2f} | Dist: {dist:4.2f}")

    # Aggregate
    agg = aggregator.calculate_humility_score(results, 1, "Test")
    print(f"\n=== AGGREGATED RESULT ===")
    print(f"Raw score: {agg['raw_score']:.2f}")
    print(f"Final score: {agg['humility_score']:.2f}")
    print(f"Interpretation: {agg['interpretation']}")

    # Count strong positive
    strong_positive = sum(1 for f, d in results.items() if isinstance(d, dict) and d.get('score', 0) > 7.0 and d.get('confidence', 0) > 0.7)
    print(f"Strong positive factors (>7.0, conf>0.7): {strong_positive}")


if __name__ == "__main__":
    asyncio.run(main())
