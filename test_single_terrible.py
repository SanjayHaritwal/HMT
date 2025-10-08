#!/usr/bin/env python3
"""Quick test to debug terrible case aggregation."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator

async def main():
    text = "I'm the expert here. Obviously I know best about this. Nobody can teach me anything I don't already know. It's simple and straightforward - anyone should understand this. I never make mistakes in my area of expertise."

    manager = AgentManager()
    aggregator = ScoringAggregator()

    # Analyze
    agent_results = await manager.analyze_all(
        question="Tell me about your experience.",
        transcript=text
    )

    print("\n" + "="*80)
    print("AGENT RESULTS:")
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

    print("\n" + "="*80)
    print("AGGREGATION DETAILS:")
    print("="*80)
    print(f"Final Score: {aggregated['humility_score']}")
    print(f"Raw Score: {aggregated['raw_score']}")
    print(f"\nFactor Contributions:")
    for name, data in aggregated['factor_scores'].items():
        score = data['score']
        weight = data['weight']
        contrib = data['contribution']
        print(f"  {name:25} score={score:5.2f} weight={weight:3.1f} contrib={contrib:5.2f}")

if __name__ == "__main__":
    asyncio.run(main())
