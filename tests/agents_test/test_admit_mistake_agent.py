#!/usr/bin/env python3
"""
AdmitMistake Agent Test Suite

Comprehensive testing for the AdmitMistake humility factor agent.

Tests verify:
- Strong admission detection (high scores)
- Moderate admission detection (medium scores)
- Weak admission detection (low-medium scores)
- Denial/blame-shifting detection (low scores)
- Edge case handling
- Nuanced situation analysis

Usage:
    python tests/agents_test/test_admit_mistake_agent.py
    pytest tests/agents_test/test_admit_mistake_agent.py -v
"""

import os
import sys
import asyncio
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import test framework
from tests.agents_test.test_framework import AgentTester
from tests.agents_test.test_data.admit_mistake_transcripts import (
    get_all_test_cases,
    get_test_cases_by_category,
    TOTAL_TESTS,
    CATEGORIES
)

# Import agent
from backend.core.agents.factor_agents.admit_mistake import AdmitMistakeAgent


class AdmitMistakeAgentTester(AgentTester):
    """
    Specialized tester for AdmitMistake agent.

    Extends AgentTester with AdmitMistake-specific functionality.
    """

    def __init__(self):
        super().__init__(
            agent_class=AdmitMistakeAgent,
            agent_name="AdmitMistake"
        )


async def run_full_test_suite(verbose: bool = True, save_report: bool = True):
    """
    Run complete test suite for AdmitMistake agent.

    Args:
        verbose: Print detailed output if True
        save_report: Save JSON report if True

    Returns:
        Test report dictionary
    """
    print(f"{'='*80}")
    print("ADMITMISTAKE AGENT TEST SUITE")
    print(f"{'='*80}")
    print(f"\nTest Suite Overview:")
    print(f"  Total Test Cases: {TOTAL_TESTS}")
    print(f"  Categories: {len(CATEGORIES)}")
    print(f"\nCategory Breakdown:")
    for category, count in CATEGORIES.items():
        print(f"  - {category.replace('_', ' ').title()}: {count} tests")
    print()

    # Initialize tester
    tester = AdmitMistakeAgentTester()
    tester.load_agent()

    # Load all test cases
    test_cases = get_all_test_cases()

    # Run tests
    results = await tester.run_all_tests(test_cases, verbose=verbose)

    # Generate report
    report = tester.generate_report(results, test_cases)

    # Print report
    tester.print_report(report)

    # Save report
    if save_report:
        report_dir = project_root / "tests" / "agents_test" / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = report_dir / f"admit_mistake_results_{timestamp}.json"

        tester.save_results(report, str(report_path))

        # Also save latest
        latest_path = report_dir / "admit_mistake_results_latest.json"
        tester.save_results(report, str(latest_path))

    return report


async def run_category_tests(category: str, verbose: bool = True):
    """
    Run tests for a specific category only.

    Args:
        category: Category name (e.g., "strong_admission")
        verbose: Print detailed output if True

    Returns:
        Test report dictionary
    """
    print(f"\nRunning tests for category: {category}")

    # Initialize tester
    tester = AdmitMistakeAgentTester()
    tester.load_agent()

    # Load category test cases
    test_cases = get_test_cases_by_category(category)

    if not test_cases:
        print(f"No test cases found for category: {category}")
        return None

    # Run tests
    results = await tester.run_all_tests(test_cases, verbose=verbose)

    # Generate report
    report = tester.generate_report(results, test_cases)

    # Print report
    tester.print_report(report)

    return report


async def run_single_test(test_id: str, verbose: bool = True):
    """
    Run a single test by ID.

    Args:
        test_id: Test case ID (e.g., "1.1", "2.3")
        verbose: Print detailed output if True

    Returns:
        Test result
    """
    from tests.agents_test.test_data.admit_mistake_transcripts import get_test_case_by_id

    print(f"\nRunning single test: {test_id}")

    # Initialize tester
    tester = AdmitMistakeAgentTester()
    tester.load_agent()

    # Get test case
    test_case = get_test_case_by_id(test_id)

    if not test_case:
        print(f"Test case not found: {test_id}")
        return None

    # Run test
    result = await tester.run_test_case(test_case)

    # Print result
    status = "✓ PASS" if result.passed else "✗ FAIL"
    print(f"\n{status}: {result.test_name}")
    print(f"  Score: {result.actual_score:.2f} (expected {result.expected_range[0]:.1f}-{result.expected_range[1]:.1f})")
    print(f"  Confidence: {result.actual_confidence:.2f}")
    print(f"  Justification: {result.justification}")
    print(f"  Execution time: {result.execution_time:.2f}s")

    if result.evidence:
        print(f"  Evidence spans: {len(result.evidence)}")
        for i, ev in enumerate(result.evidence[:3], 1):
            print(f"    {i}. \"{ev.get('text', 'N/A')}\"")

    if not result.passed:
        print(f"  Error: {result.error or 'Score/confidence out of expected range'}")

    return result


async def analyze_failed_tests(report: dict):
    """
    Analyze failed tests and provide insights.

    Args:
        report: Test report dictionary
    """
    if not report['failed_tests']:
        print("\n✓ No failed tests to analyze!")
        return

    print(f"\n{'='*80}")
    print("FAILED TESTS ANALYSIS")
    print(f"{'='*80}")

    for failed in report['failed_tests']:
        print(f"\nTest {failed['test_id']}: {failed['test_name']}")
        print(f"  Issue: {failed['issue']}")
        print(f"  Expected range: {failed['expected_range'][0]:.1f}-{failed['expected_range'][1]:.1f}")
        print(f"  Actual score: {failed['actual_score']:.1f}")
        print(f"  Deviation: {failed['actual_score'] - failed['expected_range'][1]:.1f} from upper bound")

        # Find the detailed result
        detailed_result = next(
            (r for r in report['detailed_results'] if r['test_id'] == failed['test_id']),
            None
        )

        if detailed_result:
            print(f"  Agent's justification: {detailed_result['justification'][:150]}...")

            # Analyze metadata if available
            if detailed_result.get('metadata'):
                meta = detailed_result['metadata']
                if 'admission_count' in meta:
                    print(f"  Patterns detected:")
                    print(f"    - Admissions: {meta.get('admission_count', 0)}")
                    print(f"    - Deflections: {meta.get('deflection_count', 0)}")
                    print(f"    - Denials: {meta.get('denial_count', 0)}")

                if 'analysis_type' in meta:
                    print(f"  Analysis type: {meta['analysis_type']}")
                    if meta['analysis_type'] == 'hybrid':
                        print(f"    - LLM score: {meta.get('llm_score', 'N/A')}")
                        print(f"    - Rule score: {meta.get('rule_score', 'N/A')}")

    print(f"\n{'='*80}\n")


async def quick_validation():
    """
    Quick validation test - run just a few key tests.

    Returns:
        True if validation passes, False otherwise
    """
    print("\nRunning quick validation...")

    # Test a few representative cases
    validation_ids = ["1.1", "2.1", "3.1", "4.1", "5.1", "6.1"]

    tester = AdmitMistakeAgentTester()
    tester.load_agent()

    passed = 0
    total = len(validation_ids)

    from tests.agents_test.test_data.admit_mistake_transcripts import get_test_case_by_id

    for test_id in validation_ids:
        test_case = get_test_case_by_id(test_id)
        if test_case:
            result = await tester.run_test_case(test_case)
            if result.passed:
                passed += 1
                print(f"  ✓ {test_id}: {result.test_name}")
            else:
                print(f"  ✗ {test_id}: {result.test_name}")

    success = passed == total
    print(f"\nQuick validation: {passed}/{total} passed")
    print(f"Result: {'✓ PASS' if success else '✗ FAIL'}")

    return success


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="AdmitMistake Agent Test Suite")
    parser.add_argument(
        '--category',
        help="Run only tests in specified category"
    )
    parser.add_argument(
        '--test',
        help="Run only specific test by ID (e.g., '1.1')"
    )
    parser.add_argument(
        '--quick',
        action='store_true',
        help="Run quick validation only"
    )
    parser.add_argument(
        '--no-save',
        action='store_true',
        help="Don't save report to file"
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help="Minimal output"
    )
    parser.add_argument(
        '--analyze',
        action='store_true',
        help="Include failed test analysis"
    )

    args = parser.parse_args()

    # Run appropriate test mode
    if args.quick:
        # Quick validation
        success = asyncio.run(quick_validation())
        sys.exit(0 if success else 1)

    elif args.test:
        # Single test
        result = asyncio.run(run_single_test(args.test, verbose=not args.quiet))
        sys.exit(0 if result and result.passed else 1)

    elif args.category:
        # Category tests
        report = asyncio.run(run_category_tests(args.category, verbose=not args.quiet))
        if report and args.analyze:
            asyncio.run(analyze_failed_tests(report))
        sys.exit(0 if report and report['pass_rate'] >= 0.8 else 1)

    else:
        # Full test suite
        report = asyncio.run(run_full_test_suite(
            verbose=not args.quiet,
            save_report=not args.no_save
        ))

        if args.analyze:
            asyncio.run(analyze_failed_tests(report))

        # Exit with appropriate code
        sys.exit(0 if report['pass_rate'] >= 0.85 else 1)


if __name__ == "__main__":
    main()
