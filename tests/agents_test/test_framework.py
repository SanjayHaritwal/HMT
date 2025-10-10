"""
Test Framework for AHP Humility Agents

Provides reusable testing infrastructure for all agent testing.

Components:
- AgentTestCase: Test case data structure
- AgentTestResult: Test execution result
- AgentTester: Base class for testing agents
- Utility functions for report generation
"""

import os
import sys
import json
import time
import asyncio
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


@dataclass
class AgentTestCase:
    """
    Represents a single test case for an agent.

    Attributes:
        test_id: Unique identifier (e.g., "1.1", "2.3")
        test_name: Descriptive name
        category: Test category (e.g., "strong_admission", "edge_case")
        transcript: Candidate's answer text
        question: Interview question text
        expected_score_min: Minimum expected score (0-10)
        expected_score_max: Maximum expected score (0-10)
        expected_confidence_min: Minimum expected confidence (0-1)
        description: What this test validates
        tags: List of tags for categorization
    """
    test_id: str
    test_name: str
    category: str
    transcript: str
    question: str
    expected_score_min: float
    expected_score_max: float
    expected_confidence_min: float
    description: str
    tags: List[str]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class AgentTestResult:
    """
    Represents the result of executing a test case.

    Attributes:
        test_id: Test case identifier
        test_name: Test case name
        passed: Whether test passed
        actual_score: Score returned by agent
        expected_range: Expected score range (min, max)
        actual_confidence: Confidence returned by agent
        justification: Agent's justification text
        evidence: List of evidence spans
        error: Error message if test failed
        execution_time: Time taken in seconds
        agent_name: Name of agent tested
        metadata: Additional test metadata
    """
    test_id: str
    test_name: str
    passed: bool
    actual_score: float
    expected_range: Tuple[float, float]
    actual_confidence: float
    justification: str
    evidence: List[Dict[str, Any]]
    error: Optional[str]
    execution_time: float
    agent_name: str
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "test_id": self.test_id,
            "test_name": self.test_name,
            "passed": self.passed,
            "actual_score": self.actual_score,
            "expected_range": list(self.expected_range),
            "actual_confidence": self.actual_confidence,
            "justification": self.justification,
            "evidence": self.evidence,
            "error": self.error,
            "execution_time": self.execution_time,
            "agent_name": self.agent_name,
            "metadata": self.metadata or {}
        }


class AgentTester:
    """
    Base class for testing agents.

    Provides common functionality for loading agents, running tests,
    verifying results, and generating reports.
    """

    def __init__(self, agent_class, agent_name: str):
        """
        Initialize agent tester.

        Args:
            agent_class: Agent class to test (e.g., AdmitMistakeAgent)
            agent_name: Name of agent for reporting
        """
        self.agent_class = agent_class
        self.agent_name = agent_name
        self.agent = None

    def load_agent(self):
        """
        Load and initialize the agent.

        Returns:
            Initialized agent instance
        """
        try:
            self.agent = self.agent_class()
            print(f"✓ Loaded {self.agent_name} agent")
            return self.agent
        except Exception as e:
            print(f"✗ Failed to load {self.agent_name} agent: {e}")
            raise

    async def run_test_case(self, test_case: AgentTestCase) -> AgentTestResult:
        """
        Execute a single test case.

        Args:
            test_case: Test case to execute

        Returns:
            AgentTestResult with test outcome
        """
        start_time = time.time()
        error = None
        actual_score = 5.0  # Default neutral score
        actual_confidence = 0.0
        justification = ""
        evidence = []
        metadata = {}

        try:
            # Call agent's analyze method
            result = await self.agent.analyze(
                test_case.question,
                test_case.transcript
            )

            # Extract results
            actual_score = result.get('score', 5.0)
            actual_confidence = result.get('confidence', 0.0)
            justification = result.get('justification', 'No justification provided')
            evidence = result.get('evidence', [])
            metadata = result.get('metadata', {})

        except Exception as e:
            error = f"Execution error: {str(e)}"
            print(f"  ✗ Test {test_case.test_id} execution error: {e}")

        execution_time = time.time() - start_time

        # Verify score and confidence
        score_passed = self.verify_score(
            actual_score,
            (test_case.expected_score_min, test_case.expected_score_max)
        )
        confidence_passed = self.verify_confidence(
            actual_confidence,
            test_case.expected_confidence_min
        )

        passed = score_passed and confidence_passed and error is None

        return AgentTestResult(
            test_id=test_case.test_id,
            test_name=test_case.test_name,
            passed=passed,
            actual_score=actual_score,
            expected_range=(test_case.expected_score_min, test_case.expected_score_max),
            actual_confidence=actual_confidence,
            justification=justification,
            evidence=evidence,
            error=error,
            execution_time=execution_time,
            agent_name=self.agent_name,
            metadata=metadata
        )

    async def run_all_tests(
        self,
        test_cases: List[AgentTestCase],
        verbose: bool = True
    ) -> List[AgentTestResult]:
        """
        Execute all test cases.

        Args:
            test_cases: List of test cases to execute
            verbose: Print progress if True

        Returns:
            List of AgentTestResult objects
        """
        results = []

        if verbose:
            print(f"\n{'='*80}")
            print(f"{self.agent_name.upper()} AGENT TEST SUITE")
            print(f"{'='*80}")
            print(f"\nTotal tests: {len(test_cases)}\n")

        # Group tests by category
        categories = {}
        for test in test_cases:
            if test.category not in categories:
                categories[test.category] = []
            categories[test.category].append(test)

        # Run tests by category
        for category, tests in categories.items():
            if verbose:
                print(f"\nCategory: {category.replace('_', ' ').title()} ({len(tests)} tests)")

            for test_case in tests:
                result = await self.run_test_case(test_case)
                results.append(result)

                if verbose:
                    status = "✓ PASS" if result.passed else "✗ FAIL"
                    score_str = f"{result.actual_score:.1f}/10.0"
                    expected_str = f"({result.expected_range[0]:.1f}-{result.expected_range[1]:.1f})"
                    print(f"  {status}: Test {result.test_id} - {result.test_name:40s} Score: {score_str} {expected_str}")

                    if not result.passed and result.error:
                        print(f"    Error: {result.error}")
                    elif not result.passed:
                        if not self.verify_score(result.actual_score, result.expected_range):
                            print(f"    Score out of range: expected {expected_str}, got {result.actual_score:.1f}")
                        if not self.verify_confidence(result.actual_confidence, test_case.expected_confidence_min):
                            print(f"    Confidence too low: expected >={test_case.expected_confidence_min:.2f}, got {result.actual_confidence:.2f}")

        return results

    def verify_score(
        self,
        actual: float,
        expected_range: Tuple[float, float]
    ) -> bool:
        """
        Verify if score is within expected range.

        Args:
            actual: Actual score from agent
            expected_range: (min, max) expected score range

        Returns:
            True if score is within range
        """
        min_score, max_score = expected_range
        return min_score <= actual <= max_score

    def verify_confidence(
        self,
        actual: float,
        expected_min: float
    ) -> bool:
        """
        Verify if confidence meets minimum threshold.

        Args:
            actual: Actual confidence from agent
            expected_min: Minimum expected confidence

        Returns:
            True if confidence >= expected_min
        """
        return actual >= expected_min

    def generate_report(
        self,
        results: List[AgentTestResult],
        test_cases: List[AgentTestCase]
    ) -> Dict[str, Any]:
        """
        Generate comprehensive test report.

        Args:
            results: List of test results
            test_cases: List of original test cases

        Returns:
            Report dictionary
        """
        total_tests = len(results)
        passed_tests = sum(1 for r in results if r.passed)
        failed_tests = total_tests - passed_tests
        pass_rate = passed_tests / total_tests if total_tests > 0 else 0.0

        # Calculate average metrics
        avg_score = sum(r.actual_score for r in results) / total_tests if total_tests > 0 else 0.0
        avg_confidence = sum(r.actual_confidence for r in results) / total_tests if total_tests > 0 else 0.0
        total_time = sum(r.execution_time for r in results)
        avg_time = total_time / total_tests if total_tests > 0 else 0.0

        # Group by category
        categories = {}
        for test_case in test_cases:
            if test_case.category not in categories:
                categories[test_case.category] = {"total": 0, "passed": 0, "failed": 0}
            categories[test_case.category]["total"] += 1

        for result in results:
            test_case = next((t for t in test_cases if t.test_id == result.test_id), None)
            if test_case:
                if result.passed:
                    categories[test_case.category]["passed"] += 1
                else:
                    categories[test_case.category]["failed"] += 1

        # Failed tests details
        failed_test_details = [
            {
                "test_id": r.test_id,
                "test_name": r.test_name,
                "expected_range": list(r.expected_range),
                "actual_score": r.actual_score,
                "issue": r.error or f"Score out of range" if not self.verify_score(r.actual_score, r.expected_range) else "Confidence too low"
            }
            for r in results if not r.passed
        ]

        # Confidence distribution
        high_conf = sum(1 for r in results if r.actual_confidence >= 0.8)
        med_conf = sum(1 for r in results if 0.6 <= r.actual_confidence < 0.8)
        low_conf = sum(1 for r in results if r.actual_confidence < 0.6)

        # Performance
        fastest_test = min(results, key=lambda r: r.execution_time) if results else None
        slowest_test = max(results, key=lambda r: r.execution_time) if results else None

        report = {
            "agent": self.agent_name,
            "test_date": datetime.now().isoformat(),
            "total_tests": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "pass_rate": pass_rate,
            "average_score": avg_score,
            "average_confidence": avg_confidence,
            "total_time": total_time,
            "average_time": avg_time,
            "categories": categories,
            "failed_tests": failed_test_details,
            "confidence_distribution": {
                "high (0.8-1.0)": high_conf,
                "medium (0.6-0.8)": med_conf,
                "low (0.0-0.6)": low_conf
            },
            "performance": {
                "fastest_test": fastest_test.test_name if fastest_test else None,
                "fastest_time": fastest_test.execution_time if fastest_test else 0.0,
                "slowest_test": slowest_test.test_name if slowest_test else None,
                "slowest_time": slowest_test.execution_time if slowest_test else 0.0
            },
            "detailed_results": [r.to_dict() for r in results]
        }

        return report

    def print_report(self, report: Dict[str, Any]):
        """
        Print formatted test report to console.

        Args:
            report: Report dictionary from generate_report()
        """
        print(f"\n{'='*80}")
        print("TEST SUMMARY")
        print(f"{'='*80}")
        print(f"Total Tests:        {report['total_tests']}")
        print(f"Passed:             {report['passed']} ({report['pass_rate']*100:.1f}%)")
        print(f"Failed:             {report['failed']} ({(1-report['pass_rate'])*100:.1f}%)")
        print(f"Average Score:      {report['average_score']:.2f}/10.0")
        print(f"Average Confidence: {report['average_confidence']:.2f}")
        print(f"Total Time:         {report['total_time']:.2f} seconds")
        print(f"Average Time:       {report['average_time']:.2f} seconds/test")

        if report['failed_tests']:
            print(f"\nFailed Tests:")
            for failed in report['failed_tests']:
                print(f"  - Test {failed['test_id']} - {failed['test_name']}: {failed['issue']}")
                print(f"    Expected: {failed['expected_range'][0]:.1f}-{failed['expected_range'][1]:.1f}, Got: {failed['actual_score']:.1f}")

        print(f"\nPerformance:")
        print(f"  Fastest Test: {report['performance']['fastest_time']:.2f}s ({report['performance']['fastest_test']})")
        print(f"  Slowest Test: {report['performance']['slowest_time']:.2f}s ({report['performance']['slowest_test']})")

        conf_dist = report['confidence_distribution']
        print(f"\nConfidence Distribution:")
        print(f"  High (0.8-1.0):   {conf_dist['high (0.8-1.0)']} tests ({conf_dist['high (0.8-1.0)']/report['total_tests']*100:.1f}%)")
        print(f"  Medium (0.6-0.8):  {conf_dist['medium (0.6-0.8)']} tests ({conf_dist['medium (0.6-0.8)']/report['total_tests']*100:.1f}%)")
        print(f"  Low (0.0-0.6):     {conf_dist['low (0.0-0.6)']} tests ({conf_dist['low (0.0-0.6)']/report['total_tests']*100:.1f}%)")

        print(f"\n{'='*80}")
        print("RECOMMENDATIONS")
        print(f"{'='*80}")

        if report['pass_rate'] >= 0.9:
            print("✓ Excellent performance! Agent is ready for production use.")
        elif report['pass_rate'] >= 0.75:
            print("⚠ Good performance with minor issues. Review failed tests.")
        else:
            print("✗ Significant issues detected. Agent needs improvements.")

        if report['failed_tests']:
            print(f"\nReview the {len(report['failed_tests'])} failed test(s) above.")

        print(f"{'='*80}\n")

    def save_results(self, report: Dict[str, Any], filepath: str):
        """
        Save test results to JSON file.

        Args:
            report: Report dictionary
            filepath: Path to save JSON file
        """
        # Ensure directory exists
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)

        # Save to file
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"✓ Results saved to: {filepath}")


# Utility functions

def load_test_cases_from_file(filepath: str) -> List[AgentTestCase]:
    """
    Load test cases from Python file.

    Args:
        filepath: Path to Python file with test cases

    Returns:
        List of AgentTestCase objects
    """
    # This is a placeholder - implement based on your file format
    pass


def calculate_pass_rate(results: List[AgentTestResult]) -> float:
    """
    Calculate pass rate from results.

    Args:
        results: List of test results

    Returns:
        Pass rate as fraction (0.0 to 1.0)
    """
    if not results:
        return 0.0
    passed = sum(1 for r in results if r.passed)
    return passed / len(results)


def compare_scores(
    actual: float,
    expected_min: float,
    expected_max: float,
    tolerance: float = 0.0
) -> bool:
    """
    Compare actual score against expected range with tolerance.

    Args:
        actual: Actual score
        expected_min: Minimum expected score
        expected_max: Maximum expected score
        tolerance: Additional tolerance beyond range

    Returns:
        True if score is within range (including tolerance)
    """
    return (expected_min - tolerance) <= actual <= (expected_max + tolerance)


def format_test_output(results: List[AgentTestResult]) -> str:
    """
    Format test results as readable string.

    Args:
        results: List of test results

    Returns:
        Formatted string
    """
    lines = []
    for result in results:
        status = "PASS" if result.passed else "FAIL"
        lines.append(
            f"[{status}] {result.test_name}: "
            f"score={result.actual_score:.2f} "
            f"(expected {result.expected_range[0]:.1f}-{result.expected_range[1]:.1f}), "
            f"confidence={result.actual_confidence:.2f}"
        )
    return "\n".join(lines)
