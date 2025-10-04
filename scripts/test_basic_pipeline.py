#!/usr/bin/env python3
"""
Basic Pipeline Integration Test

This script tests the core analysis pipeline with minimal dependencies:
- Tests components in isolation
- Skips TTS if ElevenLabs is blocked
- Uses mock transcript data
- Tests agents with complete prompts
- Generates basic report
- Clear success/failure for each step

Use this to verify the core system works before testing full features.
"""

import sys
import asyncio
from pathlib import Path
import logging

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator
from backend.services.storage.session_manager import SessionManager
from backend.services.reporting.report_generator import ReportGenerator
from backend.models.schemas import (
    InterviewQuestion,
    TranscriptSegment,
    FactorName
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Test data
TEST_QUESTION = InterviewQuestion(
    question_id="q1",
    question_text="Tell me about a time when you made a mistake at work. How did you handle it?",
    context="Behavioral interview - mistake handling",
    factors_targeted=[FactorName.ADMIT_MISTAKE, FactorName.LEARNER_MINDSET]
)

TEST_TRANSCRIPT = [
    TranscriptSegment(
        speaker="interviewer",
        text="Tell me about a time when you made a mistake at work. How did you handle it?",
        timestamp=0.0
    ),
    TranscriptSegment(
        speaker="candidate",
        text="Last year, I made a significant error in a project deadline estimate. I completely underestimated the complexity and told the client we could deliver in 2 weeks when it actually needed 4 weeks. When I realized my mistake, I immediately informed my manager and the client. I took full responsibility and apologized for the miscommunication. I worked extra hours to minimize the delay and implemented a new estimation process with peer review to prevent similar mistakes. It was a hard lesson, but I'm grateful for what I learned about better project scoping.",
        timestamp=2.0
    )
]


async def test_component_isolation():
    """Test each component in isolation."""
    print("\n" + "="*60)
    print("STEP 1: Component Isolation Tests")
    print("="*60)

    results = {}

    # Test 1: Agent Manager Initialization
    print("\n[1/5] Testing Agent Manager initialization...")
    try:
        agent_manager = AgentManager(enable_caching=False)
        results['agent_manager'] = '✅ SUCCESS'
        print(f"     ✓ Agent Manager initialized with {len(agent_manager.agents)} agents")
    except Exception as e:
        results['agent_manager'] = f'❌ FAILED: {str(e)}'
        print(f"     ✗ Failed: {e}")
        return results

    # Test 2: Scoring Aggregator
    print("\n[2/5] Testing Scoring Aggregator...")
    try:
        aggregator = ScoringAggregator()
        results['aggregator'] = '✅ SUCCESS'
        print("     ✓ Scoring Aggregator initialized")
    except Exception as e:
        results['aggregator'] = f'❌ FAILED: {str(e)}'
        print(f"     ✗ Failed: {e}")
        return results

    # Test 3: Session Manager
    print("\n[3/5] Testing Session Manager...")
    try:
        session_manager = SessionManager(storage_dir="data/test_sessions")
        session_id = await session_manager.create_session(
            candidate_name="Test Candidate"
        )
        results['session_manager'] = '✅ SUCCESS'
        print(f"     ✓ Session created: {session_id}")
    except Exception as e:
        results['session_manager'] = f'❌ FAILED: {str(e)}'
        print(f"     ✗ Failed: {e}")
        return results

    # Test 4: Report Generator
    print("\n[4/5] Testing Report Generator...")
    try:
        report_generator = ReportGenerator()
        results['report_generator'] = '✅ SUCCESS'
        print("     ✓ Report Generator initialized")
    except Exception as e:
        results['report_generator'] = f'❌ FAILED: {str(e)}'
        print(f"     ✗ Failed: {e}")
        return results

    # Test 5: Agent Prompt Loading
    print("\n[5/5] Testing Agent Prompt Loading...")
    try:
        prompt_status = {}
        for agent_name, agent in agent_manager.agents.items():
            if hasattr(agent, 'factor_prompts') and agent.factor_prompts:
                prompt_status[agent_name] = '✓'
            else:
                prompt_status[agent_name] = '✗'

        success_count = sum(1 for status in prompt_status.values() if status == '✓')
        results['prompt_loading'] = f'✅ {success_count}/{len(prompt_status)} agents loaded prompts'
        print(f"     ✓ {success_count}/{len(prompt_status)} agents have prompts loaded")

        for agent_name, status in prompt_status.items():
            print(f"       {status} {agent_name}")
    except Exception as e:
        results['prompt_loading'] = f'❌ FAILED: {str(e)}'
        print(f"     ✗ Failed: {e}")

    return results


async def test_agent_analysis():
    """Test agent analysis with mock transcript."""
    print("\n" + "="*60)
    print("STEP 2: Agent Analysis Test")
    print("="*60)

    print("\nQuestion:", TEST_QUESTION.question_text)
    print("\nCandidate Response:")
    for seg in TEST_TRANSCRIPT:
        if seg.speaker == "candidate":
            print(f"  {seg.text[:100]}...")

    print("\n[1/2] Running all agent analyses...")
    try:
        agent_manager = AgentManager(enable_caching=False)

        # Analyze with all agents
        results = await agent_manager.analyze_all(
            TEST_QUESTION.question_text,
            TEST_TRANSCRIPT[1].text  # Candidate's answer
        )

        print(f"     ✓ Analysis complete: {len(results)} agents returned results")
        print("\n     Agent Results:")

        for agent_name, result in sorted(results.items()):
            score = result.get('score', 0)
            confidence = result.get('confidence', 0)
            print(f"       {agent_name:20s}: score={score:5.2f}, conf={confidence:4.2f}")

        return results

    except Exception as e:
        print(f"     ✗ Analysis failed: {e}")
        logger.error("Agent analysis failed", exc_info=True)
        return None


async def test_score_aggregation(agent_results):
    """Test score aggregation."""
    print("\n" + "="*60)
    print("STEP 3: Score Aggregation Test")
    print("="*60)

    if not agent_results:
        print("     ✗ No agent results to aggregate")
        return None

    print("\n[1/2] Aggregating scores...")
    try:
        aggregator = ScoringAggregator()

        # Calculate humility score
        aggregated = aggregator.calculate_humility_score(
            agent_results,
            question_number=1,
            question_text=TEST_QUESTION.question_text
        )

        humility_score = aggregated.get('humility_score', 0)
        confidence = aggregated.get('confidence', 0)

        print(f"     ✓ Aggregation complete")
        print(f"\n     Overall Humility Score: {humility_score:.2f}/10")
        print(f"     Confidence: {confidence:.2f}")

        # Show factor breakdown
        factor_scores = aggregated.get('factor_scores', {})
        if factor_scores:
            print(f"\n     Factor Breakdown ({len(factor_scores)} factors):")
            for factor_name, score_data in sorted(factor_scores.items())[:5]:
                score = score_data.get('score', 0)
                print(f"       {factor_name:20s}: {score:5.2f}")

        return aggregated

    except Exception as e:
        print(f"     ✗ Aggregation failed: {e}")
        logger.error("Score aggregation failed", exc_info=True)
        return None


async def test_report_generation(aggregated_scores):
    """Test report generation."""
    print("\n" + "="*60)
    print("STEP 4: Report Generation Test")
    print("="*60)

    if not aggregated_scores:
        print("     ✗ No aggregated scores to generate report")
        return None

    print("\n[1/3] Creating session with data...")
    try:
        # Create session
        session_manager = SessionManager(storage_dir="data/test_sessions")
        session_id = await session_manager.create_session(
            candidate_name="Test Candidate - Basic Pipeline",
            metadata={
                "test_type": "basic_pipeline",
                "interviewer": "Automated Test"
            }
        )

        # Add question
        await session_manager.add_question(
            session_id,
            TEST_QUESTION,
            question_num=0
        )

        # Add transcript
        await session_manager.update_transcript(
            session_id,
            0,
            TEST_TRANSCRIPT
        )

        # Add scores
        await session_manager.update_scores(
            session_id,
            0,
            aggregated_scores
        )

        print(f"     ✓ Session created: {session_id}")

    except Exception as e:
        print(f"     ✗ Session creation failed: {e}")
        logger.error("Session creation failed", exc_info=True)
        return None

    print("\n[2/3] Generating PDF report...")
    try:
        report_generator = ReportGenerator()

        # Get session data
        session = session_manager.get_session(session_id)

        # Export session data as dict
        session_data = await session_manager.export_session_data(session_id)

        # Generate report
        output_path = f"data/reports/test_basic_pipeline_{session_id}.pdf"
        pdf_path = report_generator.generate_report(session_data, output_path)

        print(f"     ✓ Report generated: {pdf_path}")

        # Check file exists and size
        pdf_file = Path(pdf_path)
        if pdf_file.exists():
            size_kb = pdf_file.stat().st_size / 1024
            print(f"     ✓ Report file size: {size_kb:.1f} KB")

        return pdf_path

    except Exception as e:
        print(f"     ✗ Report generation failed: {e}")
        logger.error("Report generation failed", exc_info=True)
        return None


async def run_basic_pipeline_test():
    """Run complete basic pipeline test."""
    print("\n" + "="*70)
    print(" BASIC PIPELINE INTEGRATION TEST ".center(70, "="))
    print("="*70)

    # Step 1: Component Isolation
    component_results = await test_component_isolation()

    # Step 2: Agent Analysis
    agent_results = await test_agent_analysis()

    # Step 3: Score Aggregation
    aggregated_scores = None
    if agent_results:
        aggregated_scores = await test_score_aggregation(agent_results)

    # Step 4: Report Generation
    report_path = None
    if aggregated_scores:
        report_path = await test_report_generation(aggregated_scores)

    # Final Summary
    print("\n" + "="*70)
    print(" TEST SUMMARY ".center(70, "="))
    print("="*70)

    print("\nComponent Tests:")
    for component, result in component_results.items():
        print(f"  {component:20s}: {result}")

    print("\nPipeline Tests:")
    print(f"  {'Agent Analysis':20s}: {'✅ SUCCESS' if agent_results else '❌ FAILED'}")
    print(f"  {'Score Aggregation':20s}: {'✅ SUCCESS' if aggregated_scores else '❌ FAILED'}")
    print(f"  {'Report Generation':20s}: {'✅ SUCCESS' if report_path else '❌ FAILED'}")

    # Calculate overall success
    total_tests = len(component_results) + 3
    passed_tests = sum(1 for r in component_results.values() if '✅' in r)
    passed_tests += 1 if agent_results else 0
    passed_tests += 1 if aggregated_scores else 0
    passed_tests += 1 if report_path else 0

    print(f"\nOverall: {passed_tests}/{total_tests} tests passed")

    if passed_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED - System is working correctly!")
        return 0
    else:
        print(f"\n⚠️  {total_tests - passed_tests} test(s) failed - see details above")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(run_basic_pipeline_test())
    sys.exit(exit_code)
