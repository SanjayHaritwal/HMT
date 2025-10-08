#!/usr/bin/env python3
"""Test excellent case."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator

async def main():
    text = "I made a critical error in the product launch timeline. I take full responsibility for not catching it earlier. I immediately informed my team, apologized for the oversight, and worked overtime to correct it. I learned to always double-check critical dates."

    manager = AgentManager()
    aggregator = ScoringAggregator()

    # Analyze
    agent_results = await manager.analyze_all(
        question="Tell me about your experience.",
        transcript=text
    )

    print("\n" + "="*80)
    print("AGENT RESULTS (Excellent Case):")
    print("="*80)
    for factor_name, result in agent_results.items():
        score = result.get('score', 0)
        conf = result.get('confidence', 0)
        print(f"{factor_name:25} score={score:5.2f} conf={conf:4.2f}")

    # Aggregate
    aggregated = aggregator.calculate_humility_score(
        factor_results=agent_results,
        question_number=1,
        question_text="Tell me about your experience."
    )

    print(f"\nFinal Score: {aggregated['humility_score']} (expected 7.0-9.5)")
    print(f"Raw Score: {aggregated['raw_score']}")

if __name__ == "__main__":
    asyncio.run(main())
