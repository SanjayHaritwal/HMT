#!/usr/bin/env python3
"""
Test Complete Pipeline - Minimal Version.

Tests the complete analysis pipeline with minimal dependencies:
1. STT transcription (or mock)
2. All 10 agents analyzing transcript
3. Score aggregation
4. Cumulative analysis
"""

import asyncio
import logging
from pathlib import Path
import sys
import json
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.services.audio.stt_service import STTService
from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator
from backend.models.schemas import (
    AnalysisRequest,
    InterviewQuestion,
    TranscriptSegment,
    FactorName
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PipelineTest:
    """Minimal pipeline test."""

    def __init__(self):
        """Initialize test."""
        self.stt_service = None
        self.agent_manager = None
        self.scoring_aggregator = None
        self.test_results = []

    def log_result(self, test_name: str, passed: bool, message: str = ""):
        """Log test result."""
        status = "✅" if passed else "❌"
        print(f"{status} {test_name}: {message}")
        self.test_results.append({
            'test': test_name,
            'passed': passed,
            'message': message
        })

    async def step1_generate_transcript(self):
        """Step 1: Generate or transcribe content."""
        print("\n" + "="*80)
        print("STEP 1: GENERATE TRANSCRIPT")
        print("="*80)

        # Use a realistic sample transcript
        transcript_text = """
        I received constructive criticism about my presentation being too technical.
        At first, I felt defensive because I thought being detailed showed expertise.
        However, after reflecting on the feedback, I realized my audience needed
        simpler explanations. I changed my approach and started checking for
        understanding more frequently. The feedback really helped me improve
        my communication skills and become more audience-focused.
        """

        print(f"✅ Using sample transcript")
        print(f"   Length: {len(transcript_text)} characters")
        print(f"   Preview: {transcript_text[:100].strip()}...")

        return transcript_text.strip()

    async def step2_initialize_services(self):
        """Step 2: Initialize all services."""
        print("\n" + "="*80)
        print("STEP 2: INITIALIZE SERVICES")
        print("="*80)

        # Initialize STT (optional)
        try:
            self.stt_service = STTService()
            self.log_result(
                "STT Service",
                True,
                f"Initialized (API: {self.stt_service.has_api_key})"
            )
        except Exception as e:
            self.log_result("STT Service", False, str(e))

        # Initialize AgentManager
        try:
            self.agent_manager = AgentManager(enable_caching=False)
            num_agents = len(self.agent_manager.agents)

            self.log_result(
                "AgentManager",
                num_agents == 10,
                f"{num_agents} agents loaded"
            )

            # List all agents
            print(f"\n   Loaded agents:")
            for factor_name, agent in self.agent_manager.agents.items():
                print(f"      - {factor_name}")

        except Exception as e:
            self.log_result("AgentManager", False, str(e))
            return False

        # Initialize ScoringAggregator
        try:
            self.scoring_aggregator = ScoringAggregator()
            self.log_result(
                "ScoringAggregator",
                True,
                "Initialized"
            )
        except Exception as e:
            self.log_result("ScoringAggregator", False, str(e))
            return False

        return True

    async def step3_run_agent_analysis(self, transcript: str):
        """Step 3: Run agent analysis."""
        print("\n" + "="*80)
        print("STEP 3: RUN AGENT ANALYSIS")
        print("="*80)

        question = "Tell me about a time when you received constructive feedback. How did you handle it?"

        print(f"Question: {question}")
        print(f"Transcript preview: {transcript[:100]}...")

        try:
            # Run all agents
            agent_results = await self.agent_manager.analyze_all(
                question=question,
                transcript=transcript
            )

            num_results = len(agent_results)
            self.log_result(
                "Agent Analysis",
                num_results > 0,
                f"{num_results} agents responded"
            )

            # Display individual scores
            print(f"\n   Individual Factor Scores:")
            for factor, result in agent_results.items():
                score = result.get('score', 0)
                confidence = result.get('confidence', 0)
                print(f"      {factor}: {score:.2f}/10 (confidence: {confidence:.2f})")

            return agent_results

        except Exception as e:
            logger.error(f"Agent analysis failed: {e}", exc_info=True)
            self.log_result("Agent Analysis", False, str(e))
            return None

    async def step4_aggregate_scores(self, agent_results: dict):
        """Step 4: Aggregate scores."""
        print("\n" + "="*80)
        print("STEP 4: SCORE AGGREGATION")
        print("="*80)

        if not agent_results:
            self.log_result("Score Aggregation", False, "No agent results")
            return None

        try:
            aggregated_scores = self.scoring_aggregator.calculate_humility_score(
                factor_results=agent_results,
                question_number=1,
                question_text="Test question"
            )

            humility_score = aggregated_scores.get('humility_score', 0)

            self.log_result(
                "Score Aggregation",
                humility_score > 0,
                f"Humility score: {humility_score:.2f}/10"
            )

            print(f"\n   Aggregated Scores:")
            print(f"      Overall Humility: {humility_score:.2f}/10")

            return aggregated_scores

        except Exception as e:
            logger.error(f"Score aggregation failed: {e}", exc_info=True)
            self.log_result("Score Aggregation", False, str(e))
            return None

    async def step5_cumulative_analysis(self):
        """Step 5: Get cumulative analysis."""
        print("\n" + "="*80)
        print("STEP 5: CUMULATIVE ANALYSIS")
        print("="*80)

        try:
            cumulative = self.scoring_aggregator.get_cumulative_analysis()

            num_questions = cumulative.get('num_questions', 0)
            overall_score = cumulative.get('overall_humility_score', 0)
            factor_averages = cumulative.get('factor_averages', {})

            self.log_result(
                "Cumulative Analysis",
                num_questions > 0,
                f"{num_questions} questions analyzed"
            )

            print(f"\n   Cumulative Statistics:")
            print(f"      Questions analyzed: {num_questions}")
            print(f"      Overall humility score: {overall_score:.2f}/10")
            print(f"      Factor averages: {len(factor_averages)} factors")

            print(f"\n   Factor Averages:")
            for factor, data in factor_averages.items():
                mean = data.get('mean', 0)
                trend = data.get('trend', 'stable')
                print(f"      {factor}: {mean:.2f} ({trend})")

            return cumulative

        except Exception as e:
            logger.error(f"Cumulative analysis failed: {e}", exc_info=True)
            self.log_result("Cumulative Analysis", False, str(e))
            return None

    async def step6_verify_factors(self):
        """Step 6: Verify all 10 factors are covered."""
        print("\n" + "="*80)
        print("STEP 6: FACTOR COVERAGE")
        print("="*80)

        expected_factors = list(FactorName)
        agent_factors = list(self.agent_manager.agents.keys())

        print(f"Expected factors: {len(expected_factors)}")
        print(f"Agent coverage: {len(agent_factors)} agents")

        # Check coverage
        missing = []
        for factor in expected_factors:
            if factor.value not in agent_factors:
                missing.append(factor.value)

        if missing:
            self.log_result(
                "Factor Coverage",
                False,
                f"Missing factors: {missing}"
            )
        else:
            self.log_result(
                "Factor Coverage",
                True,
                f"All {len(expected_factors)} factors covered"
            )

            print(f"\n   All Factors:")
            for factor in expected_factors:
                print(f"      ✓ {factor.value}")

    def print_summary(self):
        """Print test summary."""
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)

        passed = sum(1 for r in self.test_results if r['passed'])
        total = len(self.test_results)

        for result in self.test_results:
            status = "✅" if result['passed'] else "❌"
            print(f"{status} {result['test']}: {result['message']}")

        print("\n" + "-"*80)
        print(f"TOTAL: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
        print("="*80)

        if passed == total:
            print("\n🎉 ALL TESTS PASSED!")
            print("\nThe complete pipeline is working:")
            print("  1. Transcript generation ✅")
            print("  2. Service initialization ✅")
            print("  3. Agent analysis (10 agents) ✅")
            print("  4. Score aggregation ✅")
            print("  5. Cumulative analysis ✅")
            print("  6. Factor coverage ✅")
        else:
            print(f"\n⚠️  {total - passed} test(s) failed")
            print("Check logs above for details")

    async def run_all_tests(self):
        """Run all pipeline tests."""
        print("\n" + "="*80)
        print("FULL PIPELINE TEST - MINIMAL")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)

        # Step 1: Generate transcript
        transcript = await self.step1_generate_transcript()

        # Step 2: Initialize services
        if not await self.step2_initialize_services():
            print("\n❌ Service initialization failed - aborting")
            return

        # Step 3: Run analysis
        agent_results = await self.step3_run_agent_analysis(transcript)

        # Step 4: Aggregate scores
        scores = await self.step4_aggregate_scores(agent_results)

        # Step 5: Cumulative analysis
        cumulative = await self.step5_cumulative_analysis()

        # Step 6: Verify factors
        await self.step6_verify_factors()

        # Print summary
        self.print_summary()


def main():
    """Run the minimal pipeline test."""
    tester = PipelineTest()

    # Run async tests
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(tester.run_all_tests())


if __name__ == "__main__":
    main()
