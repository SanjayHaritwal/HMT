"""
Test runner for LearnerMindset agent.

This script runs comprehensive tests on the LearnerMindset agent using the test
cases defined in test_data/learner_mindset_transcripts.py

Usage:
    # Run full test suite
    python tests/agents_test/test_learner_mindset_agent.py

    # Run specific category
    python tests/agents_test/test_learner_mindset_agent.py --category strong_growth

    # Run single test
    python tests/agents_test/test_learner_mindset_agent.py --test 1.1

    # Quick validation (6 tests)
    python tests/agents_test/test_learner_mindset_agent.py --quick
"""

import asyncio
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from dataclasses import asdict

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from tests.agents_test.test_data.learner_mindset_transcripts import (
    get_all_test_cases,
    get_test_by_id,
    get_tests_by_category,
    AgentTestCase,
    TEST_SUITE_INFO
)
from backend.core.agents.factor_agents.learner_mindset import LearnerMindsetAgent
from backend.models.schemas import (
    AnalysisRequest,
    InterviewQuestion,
    TranscriptSegment,
    FactorName
)


class AgentTestResult:
    """Test result for a single test case."""
    def __init__(
        self,
        test_case: AgentTestCase,
        actual_score: float,
        actual_confidence: float,
        score_passed: bool,
        confidence_passed: bool,
        execution_time_ms: float,
        error: str = None
    ):
        self.test_case = test_case
        self.actual_score = actual_score
        self.actual_confidence = actual_confidence
        self.score_passed = score_passed
        self.confidence_passed = confidence_passed
        self.passed = score_passed and confidence_passed
        self.execution_time_ms = execution_time_ms
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'test_id': self.test_case.test_id,
            'test_name': self.test_case.test_name,
            'category': self.test_case.category,
            'expected_score_range': f"{self.test_case.expected_score_min}-{self.test_case.expected_score_max}",
            'actual_score': round(self.actual_score, 2),
            'expected_confidence_min': self.test_case.expected_confidence_min,
            'actual_confidence': round(self.actual_confidence, 2),
            'score_passed': self.score_passed,
            'confidence_passed': self.confidence_passed,
            'overall_passed': self.passed,
            'execution_time_ms': round(self.execution_time_ms, 2),
            'error': self.error,
            'tags': self.test_case.tags
        }


async def run_single_test(agent: LearnerMindsetAgent, test_case: AgentTestCase) -> AgentTestResult:
    """Run a single test case."""
    print(f"  Running {test_case.test_id} - {test_case.test_name}...", end=" ")

    try:
        # Create analysis request
        request = AnalysisRequest(
            session_id=f"test_{test_case.test_id}",
            question=InterviewQuestion(
                question_id="q1",
                question_text=test_case.question,
                factors_targeted=[FactorName.LEARNER_MINDSET]
            ),
            transcript=[TranscriptSegment(
                speaker="candidate",
                text=test_case.transcript
            )],
            factors_to_analyze=[FactorName.LEARNER_MINDSET]
        )

        # Run analysis
        start_time = asyncio.get_event_loop().time()
        response = await agent.analyze(request)
        end_time = asyncio.get_event_loop().time()
        execution_time_ms = (end_time - start_time) * 1000

        # Extract score and confidence
        if response.factor_scores:
            factor_score = response.factor_scores[0]
            actual_score = factor_score.score
            actual_confidence = factor_score.confidence
        else:
            actual_score = 0.0
            actual_confidence = 0.0

        # Check if passed
        score_passed = (
            test_case.expected_score_min <= actual_score <= test_case.expected_score_max
        )
        confidence_passed = actual_confidence >= test_case.expected_confidence_min

        result = AgentTestResult(
            test_case=test_case,
            actual_score=actual_score,
            actual_confidence=actual_confidence,
            score_passed=score_passed,
            confidence_passed=confidence_passed,
            execution_time_ms=execution_time_ms
        )

        status = "✓ PASS" if result.passed else "✗ FAIL"
        print(f"{status}")

        return result

    except Exception as e:
        print(f"✗ ERROR")
        return AgentTestResult(
            test_case=test_case,
            actual_score=0.0,
            actual_confidence=0.0,
            score_passed=False,
            confidence_passed=False,
            execution_time_ms=0.0,
            error=str(e)
        )


async def run_test_suite(test_cases: List[AgentTestCase]) -> List[AgentTestResult]:
    """Run multiple test cases."""
    agent = LearnerMindsetAgent()
    results = []

    print(f"\nRunning {len(test_cases)} tests...\n")

    for test_case in test_cases:
        result = await run_single_test(agent, test_case)
        results.append(result)

    return results


def print_summary(results: List[AgentTestResult]):
    """Print test summary."""
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    failed = total - passed

    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Total Tests: {total}")
    print(f"Passed: {passed} ({100*passed/total:.1f}%)")
    print(f"Failed: {failed} ({100*failed/total:.1f}%)")
    print()

    # Category breakdown
    categories = {}
    for result in results:
        cat = result.test_case.category
        if cat not in categories:
            categories[cat] = {'total': 0, 'passed': 0}
        categories[cat]['total'] += 1
        if result.passed:
            categories[cat]['passed'] += 1

    print("Category Breakdown:")
    for cat, stats in categories.items():
        pass_rate = 100 * stats['passed'] / stats['total']
        print(f"  {cat}: {stats['passed']}/{stats['total']} ({pass_rate:.1f}%)")

    # Failed tests detail
    if failed > 0:
        print("\nFailed Tests:")
        for result in results:
            if not result.passed:
                reason = []
                if not result.score_passed:
                    reason.append(
                        f"Score {result.actual_score:.2f} not in "
                        f"[{result.test_case.expected_score_min}, "
                        f"{result.test_case.expected_score_max}]"
                    )
                if not result.confidence_passed:
                    reason.append(
                        f"Confidence {result.actual_confidence:.2f} < "
                        f"{result.test_case.expected_confidence_min}"
                    )
                if result.error:
                    reason.append(f"Error: {result.error}")

                print(f"  - {result.test_case.test_id} - {result.test_case.test_name}")
                print(f"    Reason: {'; '.join(reason)}")

    print("="*70)


def save_results(results: List[AgentTestResult], output_dir: Path):
    """Save results to JSON files."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # Create report
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = {
        'timestamp': datetime.now().isoformat(),
        'agent': 'LearnerMindset',
        'total_tests': len(results),
        'passed': sum(1 for r in results if r.passed),
        'failed': sum(1 for r in results if not r.passed),
        'pass_rate': f"{100*sum(1 for r in results if r.passed)/len(results):.1f}%",
        'test_suite_info': TEST_SUITE_INFO,
        'results': [r.to_dict() for r in results]
    }

    # Save timestamped version
    timestamped_file = output_dir / f"learner_mindset_results_{timestamp}.json"
    with open(timestamped_file, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"\nResults saved to: {timestamped_file}")

    # Save latest version
    latest_file = output_dir / "learner_mindset_results_latest.json"
    with open(latest_file, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"Latest results: {latest_file}")


async def main():
    """Main test runner."""
    parser = argparse.ArgumentParser(description='Test LearnerMindset agent')
    parser.add_argument('--category', help='Run tests for specific category')
    parser.add_argument('--test', help='Run single test by ID')
    parser.add_argument('--quick', action='store_true', help='Run quick validation (6 tests)')
    parser.add_argument('--no-save', action='store_true', help='Do not save results to file')

    args = parser.parse_args()

    # Determine which tests to run
    if args.test:
        test_cases = [get_test_by_id(args.test)]
        print(f"Running single test: {args.test}")
    elif args.category:
        test_cases = get_tests_by_category(args.category)
        print(f"Running category: {args.category}")
    elif args.quick:
        # Quick validation: one from each category
        test_cases = [
            get_test_by_id("1.1"),  # strong_growth
            get_test_by_id("2.1"),  # moderate_growth
            get_test_by_id("3.1"),  # weak_growth
            get_test_by_id("4.1"),  # fixed_mindset
            get_test_by_id("5.1"),  # edge_case
            get_test_by_id("6.1"),  # nuanced
        ]
        print("Running quick validation (6 tests)")
    else:
        test_cases = get_all_test_cases()
        print(f"Running full test suite ({len(test_cases)} tests)")

    # Run tests
    results = await run_test_suite(test_cases)

    # Print summary
    print_summary(results)

    # Save results (unless --no-save)
    if not args.no_save:
        output_dir = Path(__file__).parent / "reports"
        save_results(results, output_dir)


if __name__ == "__main__":
    asyncio.run(main())
