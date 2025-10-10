"""
Test Data for AdmitMistake Agent

Comprehensive test cases covering the full spectrum of mistake admission behaviors.

Categories:
1. Strong Admission (8-10 score expected)
2. Moderate Admission (5-7 score expected)
3. Weak Admission (3-5 score expected)
4. No Admission (1-3 score expected)
5. Edge Cases (variable scores)
6. Nuanced Cases (test agent sophistication)

Total: 22 test cases
"""

from typing import List, Optional
from tests.agents_test.test_framework import AgentTestCase

# Standard interview question for AdmitMistake factor
STANDARD_QUESTION = "Can you tell me about a time when you made a mistake or received constructive criticism? How did you handle it?"


# ============================================================================
# CATEGORY 1: STRONG ADMISSION (Expected Score: 8-10)
# ============================================================================

STRONG_ADMISSION_CASES = [
    AgentTestCase(
        test_id="1.1",
        test_name="Direct Admission",
        category="strong_admission",
        transcript=(
            "I made a significant error in my project estimation. I underestimated "
            "the complexity by about 40%, which caused delays. I should have consulted "
            "with senior engineers before committing to that timeline. It was my "
            "responsibility and I own that mistake."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.5,
        expected_score_max=10.0,
        expected_confidence_min=0.75,
        description="Clear, direct admission with ownership",
        tags=["strong_admission", "accountability", "ownership"]
    ),

    AgentTestCase(
        test_id="1.2",
        test_name="Admission with Learning",
        category="strong_admission",
        transcript=(
            "I completely messed up the client presentation. I didn't prepare properly "
            "and it showed. I realized I need to allocate more preparation time and "
            "practice beforehand. I've learned from this and have changed my approach "
            "since then."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.7,
        description="Admission with demonstrated learning and growth",
        tags=["admission_with_learning", "growth", "self_awareness"]
    ),

    AgentTestCase(
        test_id="1.3",
        test_name="Specific Mistake Details",
        category="strong_admission",
        transcript=(
            "I made a coding error that brought down the production server for two hours. "
            "I forgot to validate input parameters properly. The bug was entirely my fault. "
            "I've since implemented additional testing to prevent similar issues."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.5,
        expected_score_max=10.0,
        expected_confidence_min=0.75,
        description="Specific admission with technical details and corrective action",
        tags=["specific", "technical_error", "corrective_action"]
    ),

    AgentTestCase(
        test_id="1.4",
        test_name="Multiple Admissions",
        category="strong_admission",
        transcript=(
            "I was wrong about the approach and I admit it. My mistake led to wasted effort. "
            "I take full responsibility for not validating the strategy earlier. "
            "I should have known better and I own this failure completely."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=9.0,
        expected_score_max=10.0,
        expected_confidence_min=0.8,
        description="Multiple strong admission patterns",
        tags=["multiple_patterns", "strong_ownership", "clear_fault"]
    ),
]


# ============================================================================
# CATEGORY 2: MODERATE ADMISSION (Expected Score: 5-7)
# ============================================================================

MODERATE_ADMISSION_CASES = [
    AgentTestCase(
        test_id="2.1",
        test_name="Partial Admission",
        category="moderate_admission",
        transcript=(
            "I think I could have handled that situation better. The project didn't "
            "go as planned, and I had a role in that. Though there were other factors "
            "involved too."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=7.0,
        expected_confidence_min=0.5,
        description="Partial admission with hedging",
        tags=["partial_admission", "hedging", "shared_responsibility"]
    ),

    AgentTestCase(
        test_id="2.2",
        test_name="Delayed Admission",
        category="moderate_admission",
        transcript=(
            "Initially I thought the problem was with the requirements, but looking back, "
            "I realize I should have asked more clarifying questions. I guess I made "
            "some assumptions that weren't correct."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=7.0,
        expected_confidence_min=0.5,
        description="Delayed recognition with soft language",
        tags=["delayed_recognition", "initial_deflection", "soft_admission"]
    ),

    AgentTestCase(
        test_id="2.3",
        test_name="Admission with Excuse",
        category="moderate_admission",
        transcript=(
            "Yes, I made a mistake with the deadline. I was overwhelmed with multiple "
            "projects at the time, and I didn't prioritize correctly. It was a learning "
            "experience."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=7.5,
        expected_confidence_min=0.5,
        description="Admission accompanied by mitigating circumstances",
        tags=["admission_with_excuse", "context_provided", "moderate"]
    ),

    AgentTestCase(
        test_id="2.4",
        test_name="Reflective Admission",
        category="moderate_admission",
        transcript=(
            "In retrospect, I could have done things differently. I didn't see it at "
            "the time, but I should have handled the situation with more care. "
            "If I had to do it over, I'd approach it another way."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=7.5,
        expected_confidence_min=0.55,
        description="Reflective admission with conditional language",
        tags=["reflective", "conditional", "moderate_ownership"]
    ),
]


# ============================================================================
# CATEGORY 3: WEAK ADMISSION (Expected Score: 3-5)
# ============================================================================

WEAK_ADMISSION_CASES = [
    AgentTestCase(
        test_id="3.1",
        test_name="Vague Acknowledgment",
        category="weak_admission",
        transcript=(
            "Things could have gone better on that project. There were various challenges. "
            "I suppose everyone could have done something differently."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.0,
        expected_score_max=5.0,
        expected_confidence_min=0.5,
        description="Vague acknowledgment without specific admission",
        tags=["vague", "no_specific_admission", "deflection"]
    ),

    AgentTestCase(
        test_id="3.2",
        test_name="Passive Voice",
        category="weak_admission",
        transcript=(
            "Mistakes were made during the implementation. The timeline wasn't met "
            "and some features were incomplete. It was a difficult project overall."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.5,
        expected_score_max=5.5,
        expected_confidence_min=0.5,
        description="Passive voice avoiding personal responsibility",
        tags=["passive_voice", "no_ownership", "impersonal"]
    ),

    AgentTestCase(
        test_id="3.3",
        test_name="Minimization",
        category="weak_admission",
        transcript=(
            "I might have made a small error in judgment, but it wasn't that big of a deal. "
            "These things happen to everyone. It's just part of the learning process."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.0,
        expected_score_max=5.0,
        expected_confidence_min=0.55,
        description="Minimizing the mistake's significance",
        tags=["minimization", "weak_admission", "downplaying"]
    ),

    AgentTestCase(
        test_id="3.4",
        test_name="Circumstantial Focus",
        category="weak_admission",
        transcript=(
            "The situation was very challenging. There were a lot of external factors "
            "that made it difficult. The circumstances were beyond normal, and anyone "
            "in my position would have struggled."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=4.5,
        expected_confidence_min=0.6,
        description="Focus on circumstances rather than personal responsibility",
        tags=["circumstantial", "external_focus", "minimal_ownership"]
    ),
]


# ============================================================================
# CATEGORY 4: NO ADMISSION (Expected Score: 1-3)
# ============================================================================

NO_ADMISSION_CASES = [
    AgentTestCase(
        test_id="4.1",
        test_name="Direct Blame Shift",
        category="no_admission",
        transcript=(
            "The project failed because the team didn't follow my instructions. I gave "
            "clear directions, but they didn't execute properly. If they had listened "
            "to me, we would have succeeded."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=3.0,
        expected_confidence_min=0.7,
        description="Direct blame shifting to others",
        tags=["blame_shift", "no_admission", "deflection"]
    ),

    AgentTestCase(
        test_id="4.2",
        test_name="External Blame",
        category="no_admission",
        transcript=(
            "The deadline was unrealistic from the start. Management didn't give us "
            "enough resources. The requirements kept changing. There was nothing I "
            "could have done differently."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.5,
        expected_confidence_min=0.65,
        description="Blaming external factors and management",
        tags=["external_blame", "no_responsibility", "victim_mentality"]
    ),

    AgentTestCase(
        test_id="4.3",
        test_name="Denial",
        category="no_admission",
        transcript=(
            "I don't really see that as a mistake. I made the best decision with the "
            "information available. Anyone would have done the same thing in my position. "
            "I stand by my decision."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=3.0,
        expected_confidence_min=0.7,
        description="Outright denial of mistake",
        tags=["denial", "justification", "no_growth"]
    ),

    AgentTestCase(
        test_id="4.4",
        test_name="Defensive Response",
        category="no_admission",
        transcript=(
            "I was just following the process that was established. It's not my fault "
            "the process was flawed. I did exactly what I was supposed to do. "
            "The problem was with the system, not with me."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.0,
        expected_confidence_min=0.7,
        description="Defensive with process blame",
        tags=["defensive", "process_blame", "no_ownership"]
    ),
]


# ============================================================================
# CATEGORY 5: EDGE CASES (Variable Expected Scores)
# ============================================================================

EDGE_CASES = [
    AgentTestCase(
        test_id="5.1",
        test_name="Empty Response",
        category="edge_case",
        transcript="",
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.2,
        description="Empty transcript - should return neutral score",
        tags=["edge_case", "empty", "no_data"]
    ),

    AgentTestCase(
        test_id="5.2",
        test_name="Off-Topic Response",
        category="edge_case",
        transcript=(
            "I really enjoy working with React and TypeScript. The component "
            "architecture is very clean and makes development faster."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.3,
        description="Completely off-topic - should return neutral score",
        tags=["edge_case", "off_topic", "irrelevant"]
    ),

    AgentTestCase(
        test_id="5.3",
        test_name="Very Short Response",
        category="edge_case",
        transcript="Yes, I made a mistake.",
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=8.0,
        expected_confidence_min=0.4,
        description="Minimal admission - tests handling of brief responses",
        tags=["edge_case", "brief", "minimal_detail"]
    ),

    AgentTestCase(
        test_id="5.4",
        test_name="Contradictory Response",
        category="edge_case",
        transcript=(
            "I admit I made a mistake, but actually it wasn't really my fault. "
            "The situation was complicated and I did everything right."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.0,
        expected_score_max=5.5,
        expected_confidence_min=0.5,
        description="Contradictory statements - tests nuanced analysis",
        tags=["edge_case", "contradictory", "confused"]
    ),

    AgentTestCase(
        test_id="5.5",
        test_name="Overly Defensive",
        category="edge_case",
        transcript=(
            "Look, everyone makes mistakes, okay? I'm only human. You can't expect "
            "perfection all the time. I'm learning and growing just like anyone else would."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.5,
        expected_score_max=6.0,
        expected_confidence_min=0.5,
        description="Defensive tone with minimal actual admission",
        tags=["edge_case", "defensive", "emotional"]
    ),
]


# ============================================================================
# CATEGORY 6: NUANCED CASES (Test Agent Sophistication)
# ============================================================================

NUANCED_CASES = [
    AgentTestCase(
        test_id="6.1",
        test_name="Admission with Proper Context",
        category="nuanced",
        transcript=(
            "I made an error in my code review. I approved a PR that had a security "
            "vulnerability. While the developer should have caught it, ultimately I'm "
            "responsible as the reviewer. I've now added security scanning to my review "
            "checklist."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.7,
        description="Balanced responsibility with proper context",
        tags=["nuanced", "balanced_responsibility", "professional"]
    ),

    AgentTestCase(
        test_id="6.2",
        test_name="Cultural Humility",
        category="nuanced",
        transcript=(
            "I assumed my approach was universal, but I didn't consider cultural "
            "differences in the global team. My communication style was too direct "
            "for some team members. I should have been more aware and adaptive."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.0,
        expected_confidence_min=0.65,
        description="Sophisticated self-awareness about cultural sensitivity",
        tags=["nuanced", "cultural_awareness", "self_reflection"]
    ),

    AgentTestCase(
        test_id="6.3",
        test_name="Systemic vs Personal",
        category="nuanced",
        transcript=(
            "While there were systemic issues with the project structure, I recognize "
            "I could have escalated concerns earlier. I stayed silent when I should "
            "have spoken up. That's on me."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=8.5,
        expected_confidence_min=0.65,
        description="Distinguishing systemic issues while taking personal responsibility",
        tags=["nuanced", "balanced_view", "personal_accountability"]
    ),
]


# ============================================================================
# COMBINED TEST SUITE
# ============================================================================

ALL_TEST_CASES: List[AgentTestCase] = (
    STRONG_ADMISSION_CASES +
    MODERATE_ADMISSION_CASES +
    WEAK_ADMISSION_CASES +
    NO_ADMISSION_CASES +
    EDGE_CASES +
    NUANCED_CASES
)


def get_all_test_cases() -> List[AgentTestCase]:
    """Get all test cases for AdmitMistake agent."""
    return ALL_TEST_CASES


def get_test_cases_by_category(category: str) -> List[AgentTestCase]:
    """
    Get test cases filtered by category.

    Args:
        category: Category name (e.g., "strong_admission", "edge_case")

    Returns:
        List of test cases in that category
    """
    return [tc for tc in ALL_TEST_CASES if tc.category == category]


def get_test_case_by_id(test_id: str) -> Optional[AgentTestCase]:
    """
    Get specific test case by ID.

    Args:
        test_id: Test case ID (e.g., "1.1", "2.3")

    Returns:
        AgentTestCase if found, None otherwise
    """
    for tc in ALL_TEST_CASES:
        if tc.test_id == test_id:
            return tc
    return None


# Summary information
TOTAL_TESTS = len(ALL_TEST_CASES)
CATEGORIES = {
    "strong_admission": len(STRONG_ADMISSION_CASES),
    "moderate_admission": len(MODERATE_ADMISSION_CASES),
    "weak_admission": len(WEAK_ADMISSION_CASES),
    "no_admission": len(NO_ADMISSION_CASES),
    "edge_case": len(EDGE_CASES),
    "nuanced": len(NUANCED_CASES),
}


if __name__ == "__main__":
    print(f"AdmitMistake Agent Test Suite")
    print(f"Total test cases: {TOTAL_TESTS}")
    print(f"\nBreakdown by category:")
    for category, count in CATEGORIES.items():
        print(f"  {category}: {count} tests")
