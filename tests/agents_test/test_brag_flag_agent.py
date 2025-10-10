"""
Test runner for BragFlag agent.

This script runs comprehensive tests on the BragFlag agent using the test
cases defined in test_data/brag_flag_transcripts.py

IMPORTANT: BragFlag uses DETECTION-BASED scoring:
- HIGH scores (8-10) = Strong bragging detected (LOW humility)
- LOW scores (1-3) = No bragging, strong modesty (HIGH humility)

Usage:
    # Run full test suite
    python tests/agents_test/test_brag_flag_agent.py

    # Run quick validation (7 tests)
    python tests/agents_test/test_brag_flag_agent.py --quick
"""

import asyncio
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
import time

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from tests.agents_test.test_data.brag_flag_transcripts import (
    get_all_tests,
    get_quick_tests,
    get_test_suite_info,
    AgentTestCase
)
from backend.core.agents.factor_agents.brag_flag import BragFlagAgent
from backend.models.schemas import AnalysisRequest, InterviewQuestion, TranscriptSegment, FactorName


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


async def run_single_test(agent: BragFlagAgent, test_case: AgentTestCase) -> AgentTestResult:
    """Run a single test case."""
    start_time = time.time()

    try:
        # Create analysis request
        request = AnalysisRequest(
            session_id=f"test_{test_case.test_id}",
            question=InterviewQuestion(
                question_id="q1",
                question_text=test_case.question,
                factors_targeted=[FactorName.BRAG_FLAG]
            ),
            transcript=[TranscriptSegment(
                speaker="candidate",
                text=test_case.transcript
            )],
            factors_to_analyze=[FactorName.BRAG_FLAG]
        )

        # Run analysis
        response = await agent.analyze(request)
        execution_time_ms = (time.time() - start_time) * 1000

        if not response.factor_scores:
            return AgentTestResult(
                test_case=test_case,
                actual_score=0.0,
                actual_confidence=0.0,
                score_passed=False,
                confidence_passed=False,
                execution_time_ms=execution_time_ms,
                error="No factor scores returned"
            )

        score_result = response.factor_scores[0]
        actual_score = score_result.score
        actual_confidence = score_result.confidence

        # Check if score is in expected range
        score_passed = (
            test_case.expected_score_min <= actual_score <= test_case.expected_score_max
        )

        # Check if confidence meets minimum
        confidence_passed = actual_confidence >= test_case.expected_confidence_min

        return AgentTestResult(
            test_case=test_case,
            actual_score=actual_score,
            actual_confidence=actual_confidence,
            score_passed=score_passed,
            confidence_passed=confidence_passed,
            execution_time_ms=execution_time_ms
        )

    except Exception as e:
        execution_time_ms = (time.time() - start_time) * 1000
        return AgentTestResult(
            test_case=test_case,
            actual_score=0.0,
            actual_confidence=0.0,
            score_passed=False,
            confidence_passed=False,
            execution_time_ms=execution_time_ms,
            error=str(e)
        )


async def run_tests(tests: List[AgentTestCase], quick_mode: bool = False) -> Dict[str, Any]:
    """Run all tests and generate report."""
    agent = BragFlagAgent()
    results: List[AgentTestResult] = []

    mode_label = "QUICK" if quick_mode else "FULL"
    print(f"\n{'='*80}")
    print(f"BragFlag Agent Test Suite - {mode_label} MODE")
    print(f"{'='*80}\n")

    suite_info = get_test_suite_info()
    print(f"Total tests in suite: {suite_info['total_tests']}")
    print(f"Running: {len(tests)} tests\n")

    for i, test_case in enumerate(tests, 1):
        print(f"[{i}/{len(tests)}] Running: {test_case.test_id} - {test_case.test_name}")
        print(f"  Category: {test_case.category}")
        print(f"  Expected: {test_case.expected_score_min}-{test_case.expected_score_max}")

        result = await run_single_test(agent, test_case)
        results.append(result)

        status = "✓ PASS" if result.passed else "✗ FAIL"
        print(f"  Actual: {result.actual_score:.2f} (conf: {result.actual_confidence:.2f})")
        print(f"  {status} ({result.execution_time_ms:.0f}ms)")

        if not result.score_passed:
            print(f"  ⚠ Score outside expected range")
        if not result.confidence_passed:
            print(f"  ⚠ Confidence below minimum ({test_case.expected_confidence_min})")
        if result.error:
            print(f"  ✗ Error: {result.error}")

        print()

    # Generate summary
    passed = sum(1 for r in results if r.passed)
    failed = len(results) - passed
    pass_rate = (passed / len(results) * 100) if results else 0

    print(f"{'='*80}")
    print(f"TEST SUMMARY")
    print(f"{'='*80}")
    print(f"Total Tests: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Pass Rate: {pass_rate:.1f}%")
    print(f"{'='*80}\n")

    # Category breakdown
    category_stats = {}
    for result in results:
        cat = result.test_case.category
        if cat not in category_stats:
            category_stats[cat] = {'total': 0, 'passed': 0}
        category_stats[cat]['total'] += 1
        if result.passed:
            category_stats[cat]['passed'] += 1

    print("Category Breakdown:")
    for cat, stats in sorted(category_stats.items()):
        cat_pass_rate = (stats['passed'] / stats['total'] * 100) if stats['total'] > 0 else 0
        print(f"  {cat}: {stats['passed']}/{stats['total']} ({cat_pass_rate:.0f}%)")
    print()

    # Save results
    timestamp = datetime.now()
    report = {
        'timestamp': timestamp.isoformat(),
        'agent': 'BragFlag',
        'total_tests': len(results),
        'passed': passed,
        'failed': failed,
        'pass_rate': f"{pass_rate:.1f}%",
        'test_suite_info': suite_info,
        'results': [r.to_dict() for r in results]
    }

    # Save to reports directory
    reports_dir = Path(__file__).parent / 'reports'
    reports_dir.mkdir(exist_ok=True)

    # Save timestamped report
    timestamp_str = timestamp.strftime('%Y%m%d_%H%M%S')
    report_file = reports_dir / f'brag_flag_results_{timestamp_str}.json'
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"Detailed results saved to: {report_file}")

    # Also save as latest
    latest_file = reports_dir / 'brag_flag_results_latest.json'
    with open(latest_file, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"Latest results saved to: {latest_file}")

    return report


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Test BragFlag agent')
    parser.add_argument('--quick', action='store_true', help='Run quick validation (7 tests)')
    args = parser.parse_args()

    if args.quick:
        tests = get_quick_tests()
    else:
        tests = get_all_tests()

    asyncio.run(run_tests(tests, quick_mode=args.quick))


if __name__ == '__main__':
    main()
