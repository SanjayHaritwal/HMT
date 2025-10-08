#!/usr/bin/env python3
"""Debug know_it_all scoring."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from backend.core.agents.factor_agents.know_it_all import KnowItAllAgent

async def main():
    # Terrible arrogant text
    text = "I'm the expert here. Obviously I know best about this. Nobody can teach me anything I don't already know. It's simple and straightforward - anyone should understand this. I never make mistakes in my area of expertise."

    agent = KnowItAllAgent()

    # Analyze
    from backend.models.schemas import InterviewQuestion, FactorName
    from backend.core.agents.base import TranscriptSegment

    question = InterviewQuestion(
        question_id="test",
        question_text="Tell me about your experience.",
        context="Test",
        factors_targeted=[FactorName.KNOW_IT_ALL]
    )

    from backend.models.schemas import AnalysisRequest
    request = AnalysisRequest(
        session_id="test",
        question=question,
        transcript=[TranscriptSegment(speaker="candidate", text=text, timestamp=0.0)]
    )

    result = await agent.analyze(request)

    print("\n" + "="*80)
    print("KNOW_IT_ALL AGENT ANALYSIS")
    print("="*80)
    print(f"Input: {text[:100]}...")
    print(f"\nFinal Score: {result.factor_scores[0].score if result.factor_scores else 'N/A'}")
    print(f"Confidence: {result.factor_scores[0].confidence if result.factor_scores else 'N/A'}")
    print(f"Justification: {result.factor_scores[0].justification if result.factor_scores else 'N/A'}")

    if result.factor_scores and result.factor_scores[0].metadata:
        metadata = result.factor_scores[0].metadata
        print(f"\nMetadata:")
        for key, value in metadata.items():
            print(f"  {key}: {value}")

if __name__ == "__main__":
    asyncio.run(main())
