#!/usr/bin/env python3
"""
Performance test for optimized agent execution.

Tests the improvements from:
1. Switching from gpt-5-nano to gpt-4o-mini (20s -> 2s per call)
2. Running all agents in parallel (no sequential groups)

Expected results:
- OLD (gpt-5-nano sequential groups): ~60-180 seconds
- NEW (gpt-4o-mini all parallel): ~2-5 seconds
"""

import asyncio
import time
import sys
from pathlib import Path

# Add project root
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv(project_root / '.env', override=True)

from backend.core.orchestration.agent_manager import AgentManager


async def test_parallel_performance():
    """Test agent execution performance."""
    print("=" * 80)
    print("AGENT PERFORMANCE TEST")
    print("=" * 80)
    print()

    # Initialize agent manager
    print("Initializing AgentManager...")
    manager = AgentManager(enable_caching=False)  # Disable cache for fair test
    print(f"✓ Loaded {len(manager.agents)} agents")
    print()

    # Test question and transcript
    question = "Tell me about a time you received constructive criticism and how you handled it."
    transcript = """
    I received feedback from my manager that I was being too technical in my presentations.
    At first, I was defensive because I thought technical details were important.
    But I took time to reflect and realized they were right - my audience wasn't technical.
    I changed my approach, used more analogies and visuals, and the presentations went much better.
    I'm grateful for that feedback because it made me a better communicator.
    """

    print("Running analysis...")
    print(f"Question: {question[:60]}...")
    print(f"Transcript: {transcript[:100].strip()}...")
    print()

    # Run analysis and measure time
    start_time = time.time()
    results = await manager.analyze_all(
        question=question,
        transcript=transcript,
        use_cache=False  # Force fresh analysis
    )
    end_time = time.time()

    duration = end_time - start_time

    print()
    print("=" * 80)
    print("RESULTS")
    print("=" * 80)
    print(f"✓ Analysis completed in {duration:.2f} seconds")
    print(f"✓ Agents executed: {len(results)}/{len(manager.agents)}")
    print()

    # Show results summary
    print("Agent Results:")
    for agent_name, result in results.items():
        if isinstance(result, dict):
            score = result.get('score', 'N/A')
            confidence = result.get('confidence', 'N/A')
            score_str = f"{score:.2f}" if isinstance(score, (int, float)) else str(score)
            conf_str = f"{confidence:.2f}" if isinstance(confidence, (int, float)) else str(confidence)
            print(f"  {agent_name:25s} - Score: {score_str:>5s}  Confidence: {conf_str}")
        else:
            print(f"  {agent_name:25s} - Error: {result}")

    print()
    print("=" * 80)
    print("PERFORMANCE ANALYSIS")
    print("=" * 80)

    if duration < 5:
        print(f"✅ EXCELLENT - {duration:.2f}s (gpt-4o-mini with full parallelization)")
        print("   All agents ran simultaneously with fast model")
    elif duration < 10:
        print(f"✓ GOOD - {duration:.2f}s (gpt-4o-mini with some parallelization)")
        print("   Agents are using fast model but may not be fully parallel")
    elif duration < 30:
        print(f"⚠️ SLOW - {duration:.2f}s (possible sequential execution)")
        print("   Agents may be running sequentially or with slower model")
    else:
        print(f"❌ VERY SLOW - {duration:.2f}s (likely gpt-5-nano or sequential)")
        print("   Check that gpt-4o-mini is configured and agents run in parallel")

    print()
    print("Expected times:")
    print("  gpt-5-nano (sequential groups): ~60-180s")
    print("  gpt-5-nano (full parallel):     ~20-30s")
    print("  gpt-4o-mini (sequential):       ~6-12s")
    print("  gpt-4o-mini (full parallel):    ~2-5s  ← TARGET")
    print()

    return duration


if __name__ == "__main__":
    duration = asyncio.run(test_parallel_performance())
    sys.exit(0 if duration < 10 else 1)
