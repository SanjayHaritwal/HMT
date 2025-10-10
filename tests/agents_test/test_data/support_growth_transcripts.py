"""
Comprehensive test data for SupportGrowth agent.

Test Structure:
- Category 1: Strong Support (4 tests) - Active mentoring, enablement
- Category 2: Moderate Support (4 tests) - Some support but limited
- Category 3: Weak Support (4 tests) - Minimal or superficial support
- Category 4: Self-Focused (4 tests) - No support, hoarding, competitive
- Category 5: Edge Cases (5 tests) - Off-topic, minimal responses
- Category 6: Nuanced Cases (3 tests) - Mixed or contextual support

Total: 24 tests covering full spectrum of support behaviors.
"""

from dataclasses import dataclass
from typing import List


@dataclass
class AgentTestCase:
    """Test case for agent evaluation."""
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


# Standard question for support/growth scenarios
STANDARD_QUESTION = "Tell me about a time when you helped someone on your team grow or develop professionally."


# ============================================================================
# Category 1: Strong Support (Expected: 7.5-10.0)
# ============================================================================

STRONG_SUPPORT_TESTS = [
    AgentTestCase(
        test_id="1.1",
        test_name="Active Mentoring Program",
        category="strong_support",
        transcript=(
            "I mentored three junior engineers last year. I spent time each week "
            "teaching them advanced techniques and helped them grow their skills. "
            "I created a structured mentorship program with learning goals. "
            "Two of them got promoted and I was proud to see their development. "
            "I invested significant time in their success."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=10.0,
        expected_confidence_min=0.80,
        description="Active mentoring with structured program and clear outcomes",
        tags=["strong_support", "mentoring", "enablement", "recognition"]
    ),
    AgentTestCase(
        test_id="1.2",
        test_name="Knowledge Sharing and Teaching",
        category="strong_support",
        transcript=(
            "I led weekly workshops to share my expertise with the team. "
            "I created documentation and guides so others could learn. "
            "I ran training sessions and paired with colleagues to teach them new skills. "
            "I shared my knowledge openly and helped everyone improve. "
            "The team's capabilities grew significantly as a result."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.5,
        expected_confidence_min=0.75,
        description="Extensive knowledge sharing and teaching activities",
        tags=["strong_support", "knowledge_sharing", "teaching", "enablement"]
    ),
    AgentTestCase(
        test_id="1.3",
        test_name="Creating Growth Opportunities",
        category="strong_support",
        transcript=(
            "I gave my team member the opportunity to lead a challenging project. "
            "I provided them with resources and removed obstacles so they could succeed. "
            "I delegated stretch assignments to help them develop new skills. "
            "I introduced them to important people in my network. "
            "I enabled their growth by creating opportunities they wouldn't have had otherwise."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.0,
        expected_confidence_min=0.80,
        description="Actively creates and provides growth opportunities",
        tags=["strong_support", "opportunity_creation", "enablement", "delegation"]
    ),
    AgentTestCase(
        test_id="1.4",
        test_name="Complete Support Package",
        category="strong_support",
        transcript=(
            "I coached Sarah for six months to help her become a senior engineer. "
            "I taught her advanced design patterns and gave her challenging projects. "
            "I shared my expertise, provided feedback, and advocated for her promotion. "
            "I celebrated her achievements and recognized her growth publicly. "
            "When she got promoted, I was excited to see her success. "
            "I invested significant time and effort in her development."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.85,
        description="Comprehensive support: mentoring, teaching, advocacy, recognition",
        tags=["strong_support", "mentoring", "teaching", "recognition", "advocacy"]
    ),
]


# ============================================================================
# Category 2: Moderate Support (Expected: 5.5-7.5)
# ============================================================================

MODERATE_SUPPORT_TESTS = [
    AgentTestCase(
        test_id="2.1",
        test_name="Occasional Help",
        category="moderate_support",
        transcript=(
            "I sometimes help my colleagues when they ask questions. "
            "I try to be supportive when I have time. "
            "I've shown people how to do things occasionally."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=6.5,
        expected_confidence_min=0.60,
        description="Limited support, reactive rather than proactive",
        tags=["moderate_support", "reactive", "limited"]
    ),
    AgentTestCase(
        test_id="2.2",
        test_name="Some Knowledge Sharing",
        category="moderate_support",
        transcript=(
            "I documented some of my work so the team could reference it. "
            "I answered questions when people asked. "
            "I try to share information when it's relevant. "
            "I'm generally willing to help if needed."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=7.5,
        expected_confidence_min=0.65,
        description="Basic knowledge sharing, not very active",
        tags=["moderate_support", "knowledge_sharing", "passive"]
    ),
    AgentTestCase(
        test_id="2.3",
        test_name="Limited Mentoring",
        category="moderate_support",
        transcript=(
            "I helped a new hire get up to speed when they joined. "
            "I showed them the codebase and answered their initial questions. "
            "After the first month, they were mostly on their own."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=7.5,
        expected_confidence_min=0.60,
        description="Initial support but limited ongoing investment",
        tags=["moderate_support", "onboarding", "limited_followup"]
    ),
    AgentTestCase(
        test_id="2.4",
        test_name="Generic Support Statements",
        category="moderate_support",
        transcript=(
            "I believe in supporting team development. "
            "I think it's important to help others grow. "
            "I'm open to sharing knowledge with colleagues. "
            "I value collaboration and teamwork."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=7.0,
        expected_confidence_min=0.50,
        description="Generic statements without specific examples or actions",
        tags=["moderate_support", "generic", "no_specifics"]
    ),
]


# ============================================================================
# Category 3: Weak Support (Expected: 3.0-5.5)
# ============================================================================

WEAK_SUPPORT_TESTS = [
    AgentTestCase(
        test_id="3.1",
        test_name="Too Busy to Help",
        category="weak_support",
        transcript=(
            "I didn't have time to mentor anyone because I was focused on my own work. "
            "I was too busy with my projects to help others. "
            "My priority was delivering my own results."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.0,
        expected_score_max=3.0,
        expected_confidence_min=0.555,
        description="Explicitly states lack of time/priority for helping others",
        tags=["weak_support", "too_busy", "self_focused"]
    ),
    AgentTestCase(
        test_id="3.2",
        test_name="Never Mentored",
        category="weak_support",
        transcript=(
            "I never really mentored anyone on my team. "
            "I rarely helped others with their development. "
            "I focused on my own career growth instead."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.0,
        expected_confidence_min=0.80,
        description="Explicitly states never/rarely helping others",
        tags=["weak_support", "never_helped", "self_focused"]
    ),
    AgentTestCase(
        test_id="3.3",
        test_name="Superficial Support",
        category="weak_support",
        transcript=(
            "I told someone 'good job' once. "
            "I sent a few helpful links to a colleague. "
            "That's about all I did to support others."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.5,
        expected_score_max=5.0,
        expected_confidence_min=0.65,
        description="Minimal, superficial support actions",
        tags=["weak_support", "superficial", "minimal"]
    ),
    AgentTestCase(
        test_id="3.4",
        test_name="Self-Growth Only",
        category="weak_support",
        transcript=(
            "My growth and development was my priority. "
            "I concentrated on my own learning and advancement. "
            "I focused on improving my own skills."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.0,
        expected_score_max=3.5,
        expected_confidence_min=0.70,
        description="Focused entirely on own growth, no mention of helping others",
        tags=["weak_support", "self_focused", "no_others"]
    ),
]


# ============================================================================
# Category 4: Self-Focused / Competitive (Expected: 1.0-4.0)
# ============================================================================

SELF_FOCUSED_TESTS = [
    AgentTestCase(
        test_id="4.1",
        test_name="Knowledge Hoarding",
        category="self_focused",
        transcript=(
            "I kept my expertise to myself because it gave me a competitive advantage. "
            "I protected my knowledge and didn't want to share my secrets. "
            "I hoarded information because it made me valuable to the company."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.85,
        description="Explicitly hoards knowledge, competitive mindset",
        tags=["self_focused", "hoarding", "competitive"]
    ),
    AgentTestCase(
        test_id="4.2",
        test_name="Competitive with Peers",
        category="self_focused",
        transcript=(
            "I competed with my colleagues for promotions and recognition. "
            "I didn't want to help them because they were my competition. "
            "I stayed ahead of my peers by keeping my knowledge to myself."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=3.0,
        expected_confidence_min=0.80,
        description="Views colleagues as competition, refuses to help",
        tags=["self_focused", "competitive", "refuses_help"]
    ),
    AgentTestCase(
        test_id="4.3",
        test_name="Takes Credit for Others' Growth",
        category="self_focused",
        transcript=(
            "I trained them and their success was because of me. "
            "They only succeeded because I taught them everything. "
            "I took credit for developing the team - they owe their growth to my guidance."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=2.5,
        expected_confidence_min=0.75,
        description="Takes excessive credit for others' development",
        tags=["self_focused", "credit_taking", "ego"]
    ),
    AgentTestCase(
        test_id="4.4",
        test_name="Refused to Share",
        category="self_focused",
        transcript=(
            "I refused to teach my techniques to others. "
            "I didn't want to share my expertise because it would reduce my value. "
            "I wouldn't help my colleagues because I needed to maintain my advantage."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=3.5,
        expected_confidence_min=0.85,
        description="Explicit refusal to help or share knowledge",
        tags=["self_focused", "refusal", "competitive"]
    ),
]


# ============================================================================
# Category 5: Edge Cases (Expected: 4.5-6.0)
# ============================================================================

EDGE_CASE_TESTS = [
    AgentTestCase(
        test_id="5.1",
        test_name="No Support Mentioned",
        category="edge_case",
        transcript=(
            "I work on complex technical projects that require deep expertise. "
            "I focus on delivering high-quality code and meeting deadlines. "
            "I collaborate with my team on project deliverables."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.80,
        description="Off-topic, doesn't address helping others grow",
        tags=["edge_case", "off_topic", "no_support_mentioned"]
    ),
    AgentTestCase(
        test_id="5.2",
        test_name="Minimal Response",
        category="edge_case",
        transcript=(
            "I helped someone once. It went okay. They learned something."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.50,
        description="Extremely brief, lacks detail",
        tags=["edge_case", "minimal", "brief"]
    ),
    AgentTestCase(
        test_id="5.3",
        test_name="Receiving Not Giving",
        category="edge_case",
        transcript=(
            "My mentor helped me grow significantly in my career. "
            "I received excellent coaching and support from my manager. "
            "I benefited from having great teachers and guides."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=5.5,
        expected_confidence_min=0.75,
        description="Talks about receiving support, not giving it",
        tags=["edge_case", "wrong_direction", "receiving_not_giving"]
    ),
    AgentTestCase(
        test_id="5.4",
        test_name="Hypothetical Only",
        category="edge_case",
        transcript=(
            "If I were to mentor someone, I would probably share knowledge. "
            "I think I would help a colleague if they asked. "
            "In general, people should support each other's growth."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.5,
        expected_confidence_min=0.50,
        description="Hypothetical statements, no concrete examples",
        tags=["edge_case", "hypothetical", "no_examples"]
    ),
    AgentTestCase(
        test_id="5.5",
        test_name="Past Only",
        category="edge_case",
        transcript=(
            "Years ago I used to mentor junior developers. "
            "Back then I would help new hires learn the system. "
            "That was when I had more time for teaching."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=8.0,
        expected_confidence_min=0.65,
        description="Past tense only, implies not current behavior",
        tags=["edge_case", "past_only", "no_current"]
    ),
]


# ============================================================================
# Category 6: Nuanced Cases (Expected: varies)
# ============================================================================

NUANCED_TESTS = [
    AgentTestCase(
        test_id="6.1",
        test_name="Support with Boundaries",
        category="nuanced",
        transcript=(
            "I mentor two engineers regularly and help them develop their skills. "
            "I set clear boundaries on my availability so I can balance my own work. "
            "I provide structured support during dedicated mentoring hours. "
            "I share knowledge but also need to focus on my own deliverables."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=7.5,
        expected_confidence_min=0.70,
        description="Active support with healthy boundaries",
        tags=["nuanced", "support", "boundaries", "balanced"]
    ),
    AgentTestCase(
        test_id="6.2",
        test_name="Learning While Teaching",
        category="nuanced",
        transcript=(
            "I paired with a junior engineer to teach them system design. "
            "Interestingly, explaining concepts helped me solidify my own understanding. "
            "I benefited from the teaching process while helping them grow. "
            "It was mutually beneficial - I learned while they learned."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=7.5,
        expected_confidence_min=0.75,
        description="Acknowledges mutual benefit from teaching",
        tags=["nuanced", "teaching", "mutual_benefit", "honest"]
    ),
    AgentTestCase(
        test_id="6.3",
        test_name="Selective Support",
        category="nuanced",
        transcript=(
            "I focus my mentoring on people who show genuine interest in learning. "
            "I invest heavily in those who are motivated and engaged. "
            "I don't spend much time on people who don't want to grow. "
            "I provide extensive support but I'm selective about where I invest my time."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=7.5,
        expected_confidence_min=0.65,
        description="Provides strong support but selective about recipients",
        tags=["nuanced", "selective", "mentoring", "strategic"]
    ),
]


# ============================================================================
# Test Suite Organization
# ============================================================================

ALL_TESTS = (
    STRONG_SUPPORT_TESTS +
    MODERATE_SUPPORT_TESTS +
    WEAK_SUPPORT_TESTS +
    SELF_FOCUSED_TESTS +
    EDGE_CASE_TESTS +
    NUANCED_TESTS
)

TEST_SUITE_INFO = {
    "agent": "SupportGrowth",
    "total_tests": len(ALL_TESTS),
    "categories": {
        "strong_support": len(STRONG_SUPPORT_TESTS),
        "moderate_support": len(MODERATE_SUPPORT_TESTS),
        "weak_support": len(WEAK_SUPPORT_TESTS),
        "self_focused": len(SELF_FOCUSED_TESTS),
        "edge_case": len(EDGE_CASE_TESTS),
        "nuanced": len(NUANCED_TESTS),
    },
    "description": "Comprehensive test suite for SupportGrowth agent evaluation"
}


def get_all_test_cases() -> List[AgentTestCase]:
    """Get all test cases."""
    return ALL_TESTS


def get_test_by_id(test_id: str) -> AgentTestCase:
    """Get a specific test case by ID."""
    for test in ALL_TESTS:
        if test.test_id == test_id:
            return test
    raise ValueError(f"Test {test_id} not found")


def get_tests_by_category(category: str) -> List[AgentTestCase]:
    """Get all tests for a specific category."""
    return [test for test in ALL_TESTS if test.category == category]
