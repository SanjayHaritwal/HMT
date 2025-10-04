#!/usr/bin/env python3
"""
Local development runner for AHP Humility Assessment System.

This script allows testing the agent system without setting up the full API.
It runs a sample analysis and displays results in a human-readable format.
"""

import sys
import os
import asyncio
import logging
from pathlib import Path
from datetime import datetime

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    env_file = project_root / ".env"
    if env_file.exists():
        load_dotenv(env_file)
except ImportError:
    pass

from backend.core.orchestration.agent_manager import AgentManager
from backend.models.schemas import (
    AnalysisRequest,
    InterviewQuestion,
    TranscriptSegment,
    FactorName
)


# Set up logging configuration
def setup_logging():
    """Configure logging for the application."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('ahp_local_run.log')
        ]
    )

    # Reduce noise from some libraries
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('httpcore').setLevel(logging.WARNING)


def print_banner():
    """Print welcome banner."""
    print("\n" + "="*80)
    print("  AHP HUMILITY ASSESSMENT SYSTEM - LOCAL RUNNER")
    print("="*80 + "\n")


def print_section(title: str):
    """Print section header."""
    print("\n" + "-"*80)
    print(f"  {title}")
    print("-"*80)


def create_sample_request() -> AnalysisRequest:
    """
    Create a sample analysis request with realistic interview data.

    Returns:
        AnalysisRequest with multi-turn transcript
    """
    # Create interview question
    question = InterviewQuestion(
        question_id="q1_mistake_handling",
        question_text="Tell me about a time when you made a significant mistake at work. How did you handle it?",
        context="Behavioral question targeting error acknowledgment and learning",
        factors_targeted=[FactorName.ADMIT_MISTAKE, FactorName.MIND_CHANGE]
    )

    # Create realistic multi-turn transcript
    transcript = [
        TranscriptSegment(
            speaker="interviewer",
            text="Tell me about a time when you made a significant mistake at work. How did you handle it?",
            timestamp_ms=0,
            segment_id="seg_001"
        ),
        TranscriptSegment(
            speaker="candidate",
            text="That's a good question. So about a year ago, I was leading a project to redesign our user authentication system. Initially, I thought we should build everything from scratch because I believed our needs were unique. I was pretty convinced that existing solutions wouldn't work for us.",
            timestamp_ms=5000,
            segment_id="seg_002"
        ),
        TranscriptSegment(
            speaker="interviewer",
            text="What happened next?",
            timestamp_ms=25000,
            segment_id="seg_003"
        ),
        TranscriptSegment(
            speaker="candidate",
            text="Well, I pushed forward with the custom approach and allocated a team of three developers for six months. About two months in, one of my team members suggested we reconsider and use an existing authentication library. At first, I dismissed it because I was committed to my original plan. But she made a really good point about the security implications and maintenance burden.",
            timestamp_ms=28000,
            segment_id="seg_004"
        ),
        TranscriptSegment(
            speaker="interviewer",
            text="How did you respond to that feedback?",
            timestamp_ms=55000,
            segment_id="seg_005"
        ),
        TranscriptSegment(
            speaker="candidate",
            text="I have to admit, I was wrong to dismiss it initially. That was my mistake - I was too attached to my original decision. After thinking about it overnight, I realized she was right. I called a team meeting the next day and said 'I made a mistake in my approach. We should seriously consider the library option.' I take full responsibility for those two months we could have saved.",
            timestamp_ms=60000,
            segment_id="seg_006"
        ),
        TranscriptSegment(
            speaker="interviewer",
            text="That's interesting. How did the team react?",
            timestamp_ms=85000,
            segment_id="seg_007"
        ),
        TranscriptSegment(
            speaker="candidate",
            text="They were actually really supportive. I think because I was direct about changing my mind and owning the mistake, they appreciated the honesty. We pivoted to using the library, and ultimately finished the project three months early. Looking back, my initial stubbornness cost us time, but I learned a valuable lesson about staying open to feedback even when you're confident in your plan.",
            timestamp_ms=90000,
            segment_id="seg_008"
        ),
        TranscriptSegment(
            speaker="interviewer",
            text="What would you do differently now?",
            timestamp_ms=115000,
            segment_id="seg_009"
        ),
        TranscriptSegment(
            speaker="candidate",
            text="Now I make it a point to actively seek out dissenting opinions, especially early in a project. I also try to stay open-minded even when I feel certain about something. That experience taught me that changing your mind when presented with good evidence isn't weakness - it's actually a strength.",
            timestamp_ms=120000,
            segment_id="seg_010"
        )
    ]

    # Create analysis request
    request = AnalysisRequest(
        session_id="local_test_session_001",
        question=question,
        transcript=transcript,
        factors_to_analyze=[FactorName.ADMIT_MISTAKE, FactorName.MIND_CHANGE],
        metadata={
            "test_run": True,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

    return request


def print_results(responses: list):
    """
    Pretty-print analysis results.

    Args:
        responses: List of AgentResponse objects
    """
    print_section("ANALYSIS RESULTS")

    for i, response in enumerate(responses, 1):
        print(f"\n{'='*80}")
        print(f"AGENT #{i}: {response.agent_id}")
        print(f"{'='*80}")

        print(f"\nAgent Type: {response.agent_type}")
        print(f"Execution Time: {response.execution_time_ms:.2f} ms")
        print(f"Timestamp: {response.timestamp}")

        if response.error:
            print(f"\n�  ERROR: {response.error}")
            continue

        if not response.factor_scores:
            print("\n�  No factor scores returned")
            continue

        # Print each factor score
        for factor_score in response.factor_scores:
            print(f"\n{'-'*80}")
            print(f"FACTOR: {factor_score.factor_name.value.upper().replace('_', ' ')}")
            print(f"{'-'*80}")

            print(f"\n=� Score: {factor_score.score:.2f} / 10.0")
            print(f"<� Confidence: {factor_score.confidence:.2f} ({factor_score.confidence*100:.0f}%)")

            print(f"\n=� Justification:")
            print(f"   {factor_score.justification}")

            # Print evidence spans
            if factor_score.evidence_spans:
                print(f"\n=� Evidence ({len(factor_score.evidence_spans)} spans):")
                for j, span in enumerate(factor_score.evidence_spans, 1):
                    print(f"\n   [{j}] ({span.start_idx}-{span.end_idx}):")
                    # Wrap long text
                    text = span.text
                    if len(text) > 100:
                        text = text[:97] + "..."
                    print(f"   \"{text}\"")
            else:
                print("\n=� Evidence: None provided")

            # Print metadata if available
            if factor_score.metadata:
                print(f"\n📊 Metadata:")
                for key, value in factor_score.metadata.items():
                    if key != "model":  # Skip some verbose fields
                        print(f"   - {key}: {value}")

    print(f"\n{'='*80}\n")


def print_summary(responses: list):
    """
    Print summary statistics.

    Args:
        responses: List of AgentResponse objects
    """
    print_section("SUMMARY")

    total_agents = len(responses)
    successful_agents = sum(1 for r in responses if r.error is None)
    total_scores = sum(len(r.factor_scores) for r in responses)
    total_time = sum(r.execution_time_ms for r in responses)

    print(f"\nTotal Agents Executed: {total_agents}")
    print(f"Successful Agents: {successful_agents}")
    print(f"Total Factor Scores: {total_scores}")
    print(f"Total Processing Time: {total_time:.2f} ms")
    print(f"Average Time per Agent: {total_time/total_agents:.2f} ms")

    # Print score breakdown
    if total_scores > 0:
        print(f"\nFactor Score Breakdown:")
        for response in responses:
            for score in response.factor_scores:
                interpretation = ""
                if score.score >= 8.0:
                    interpretation = "=� Excellent"
                elif score.score >= 6.0:
                    interpretation = "=� Good"
                elif score.score >= 4.0:
                    interpretation = "=� Moderate"
                else:
                    interpretation = "=4 Poor"

                print(f"  - {score.factor_name.value}: {score.score:.1f}/10 {interpretation}")

    print()


async def run_example_analysis():
    """
    Run an example analysis with sample data.

    This demonstrates the full pipeline:
    1. Initialize AgentManager
    2. Create sample request
    3. Run analysis
    4. Display results
    """
    logger = logging.getLogger(__name__)

    try:
        print_banner()

        # Step 1: Initialize AgentManager
        print_section("INITIALIZATION")
        print("\n=' Initializing Agent Manager...")

        # Configuration for agents (using OpenRouter format)
        config = {
            "llm_model": "openai/gpt-4o-mini",  # OpenRouter format: provider/model
            "llm_temperature": 0.3,
            "llm_max_tokens": 2000,
            "llm_timeout": 30,
            "admit_mistake": {
                "llm_weight": 0.6,
                "rule_weight": 0.4,
            },
            "mind_change": {
                "llm_weight": 0.5,
                "rule_weight": 0.3,
                "evolution_weight": 0.2,
            }
        }

        manager = AgentManager(config=config)
        print(f" AgentManager initialized with {len(manager)} agents")
        print(f"   Available factors: {[f.value for f in manager.get_available_factors()]}")

        # Step 2: Create sample request
        print_section("REQUEST PREPARATION")
        print("\n=� Creating sample analysis request...")

        request = create_sample_request()
        print(f" Request created:")
        print(f"   Session ID: {request.session_id}")
        print(f"   Question: {request.question.question_text}")
        print(f"   Transcript segments: {len(request.transcript)}")
        print(f"   Factors to analyze: {[f.value for f in request.factors_to_analyze]}")

        # Step 3: Run analysis
        print_section("RUNNING ANALYSIS")
        print("\n�  Executing agents in parallel...\n")

        start_time = asyncio.get_event_loop().time()
        responses = await manager.analyze(request)
        end_time = asyncio.get_event_loop().time()

        print(f"\n Analysis complete in {(end_time - start_time)*1000:.2f} ms")
        print(f"   Received {len(responses)} agent responses")

        # Step 4: Display results
        print_results(responses)
        print_summary(responses)

        print_section("TEST COMPLETE")
        print("\n Local test run completed successfully!\n")

        return responses

    except KeyboardInterrupt:
        logger.info("\n\n�  Test interrupted by user")
        print("\n\n�  Test interrupted by user\n")
        return None

    except Exception as e:
        logger.error(f"Test failed with error: {e}", exc_info=True)
        print(f"\n\nL ERROR: {e}\n")
        print("Check ahp_local_run.log for detailed error information.\n")
        return None


async def run_health_check():
    """
    Run a health check on the system.
    """
    print_section("HEALTH CHECK")
    print("\n<� Running system health check...\n")

    try:
        manager = AgentManager()
        health = await manager.health_check()

        print(f"Manager Status: {health['manager']}")
        print(f"LLM Client: {health['llm_client']}")
        print(f"Agents: {health['healthy_agents']}/{health['total_agents']} healthy")

        for factor, status in health['agents'].items():
            emoji = "" if status == "healthy" else "L"
            print(f"  {emoji} {factor}: {status}")

        print()

        if health['manager'] == 'healthy':
            print(" System is healthy and ready!\n")
        else:
            print("�  System has some issues. Check logs for details.\n")

    except Exception as e:
        print(f"L Health check failed: {e}\n")


def main():
    """Main entry point."""
    setup_logging()

    # Check for command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "health":
        asyncio.run(run_health_check())
    else:
        asyncio.run(run_example_analysis())


if __name__ == "__main__":
    main()
