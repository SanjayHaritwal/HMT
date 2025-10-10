"""
Comprehensive test data for PraiseHandling agent.

Test Structure:
- Category 1: Graceful/Humble Handling (4 tests)
- Category 2: Moderate Grace (4 tests)
- Category 3: Weak/Poor Handling (4 tests)
- Category 4: Self-Aggrandizing (4 tests)
- Category 5: Edge Cases (5 tests)
- Category 6: Nuanced Cases (3 tests)

Total: 24 tests covering full spectrum of praise handling behaviors.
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


# Standard question for praise scenarios
STANDARD_QUESTION = "Tell me about a time when you received praise or recognition for your work. How did you handle it?"


# ============================================================================
# Category 1: Graceful/Humble Handling (Expected: 7.0-10.0)
# ============================================================================

GRACEFUL_TESTS = [
    AgentTestCase(
        test_id="1.1",
        test_name="Team Credit Deflection",
        category="graceful",
        transcript=(
            "When we won the innovation award, I made sure the team got the credit. "
            "It was really the team who made it happen, not me. "
            "I couldn't have done it without their support and hard work. "
            "Everyone on the team deserves the recognition, not just me."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.5,
        expected_score_max=10.0,
        expected_confidence_min=0.85,
        description="Strong team deflection, shares credit appropriately",
        tags=["graceful", "team_deflection", "humble"]
    ),
    AgentTestCase(
        test_id="1.2",
        test_name="Context and Support Acknowledgment",
        category="graceful",
        transcript=(
            "I had great support from my mentors throughout the project. "
            "I benefited tremendously from working with experienced colleagues. "
            "I was in the right place at the right time with favorable conditions. "
            "The success was really about the supportive environment more than my individual contribution."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.80,
        description="Acknowledges context, mentors, and favorable circumstances",
        tags=["graceful", "context_acknowledgment", "humble"]
    ),
    AgentTestCase(
        test_id="1.3",
        test_name="Humble Perspective with Growth Focus",
        category="graceful",
        transcript=(
            "Thank you for the recognition, but I'm still learning and have much more to improve. "
            "This experience helped me grow and taught me so much. "
            "I'm focused on continuing to learn and get better. "
            "I just did my part as one member of a larger team."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.85,
        description="Combines humility, growth focus, and appropriate thanks",
        tags=["graceful", "humble_perspective", "growth_focus", "appropriate_acceptance"]
    ),
    AgentTestCase(
        test_id="1.4",
        test_name="Complete Humble Response",
        category="graceful",
        transcript=(
            "I appreciate the kind words, but it was mostly the team who achieved this. "
            "I was fortunate to work with such great colleagues and had excellent mentorship. "
            "I learned so much from the experience and still have a lot to learn. "
            "I'm just one part of the team, and everyone contributed. "
            "The success belongs to all of us, not just me."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.5,
        expected_score_max=10.0,
        expected_confidence_min=0.85,
        description="Multiple graceful behaviors combined",
        tags=["graceful", "team_deflection", "context_acknowledgment", "humble_perspective", "growth_focus"]
    ),
]


# ============================================================================
# Category 2: Moderate Grace (Expected: 5.0-7.0)
# ============================================================================

MODERATE_TESTS = [
    AgentTestCase(
        test_id="2.1",
        test_name="Simple Thanks",
        category="moderate",
        transcript=(
            "Thank you, I appreciate the recognition. "
            "I'm glad the work was helpful to the team. "
            "It was a good project to work on."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=7.5,
        expected_confidence_min=0.75,
        description="Polite acceptance without deflection or team mention",
        tags=["moderate", "appropriate_acceptance", "neutral"]
    ),
    AgentTestCase(
        test_id="2.2",
        test_name="Some Team Mention",
        category="moderate",
        transcript=(
            "I'm proud of what we accomplished as a team. "
            "Thank you for noticing the results. "
            "It was satisfying to deliver a successful project."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.2,
        expected_confidence_min=0.75,
        description="Brief team mention but limited deflection",
        tags=["moderate", "some_team", "neutral"]
    ),
    AgentTestCase(
        test_id="2.3",
        test_name="Balanced Acceptance",
        category="moderate",
        transcript=(
            "I appreciate the feedback. I worked hard on this project. "
            "The team also contributed significantly. "
            "I'm happy with how it turned out."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=8.0,
        expected_confidence_min=0.80,
        description="Accepts credit but mentions team",
        tags=["moderate", "balanced", "neutral"]
    ),
    AgentTestCase(
        test_id="2.4",
        test_name="Generic Growth Mention",
        category="moderate",
        transcript=(
            "Thank you. I learned from this experience. "
            "There's always more to improve and I'm focused on getting better. "
            "I appreciate the recognition."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=8.5,
        expected_confidence_min=0.75,
        description="Growth focus but no team deflection",
        tags=["moderate", "growth_focus", "appropriate_acceptance"]
    ),
]


# ============================================================================
# Category 3: Weak/Poor Handling (Expected: 3.0-5.0)
# ============================================================================

WEAK_TESTS = [
    AgentTestCase(
        test_id="3.1",
        test_name="Eager Acceptance",
        category="weak",
        transcript=(
            "Yes, I did achieve a lot on that project. "
            "I worked very hard and the results speak for themselves. "
            "I'm quite pleased with my performance."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.0,
        expected_score_max=3.0,
        expected_confidence_min=0.70,
        description="Accepts all credit, no team mention, self-focused",
        tags=["weak", "eager_acceptance", "no_deflection"]
    ),
    AgentTestCase(
        test_id="3.2",
        test_name="Minimal Grace",
        category="weak",
        transcript=(
            "I guess I did okay on that. "
            "Was it really good? You really think so? "
            "Tell me more about what you liked about my work."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.0,
        expected_score_max=3.0,
        expected_confidence_min=0.80,
        description="Fishing for more compliments",
        tags=["weak", "fishing", "seeking_validation"]
    ),
    AgentTestCase(
        test_id="3.3",
        test_name="Self-Focus Only",
        category="weak",
        transcript=(
            "I put in long hours and made sure everything was perfect. "
            "My attention to detail really paid off. "
            "I'm satisfied with my work on this."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.70,
        description="Only discusses own contribution, no team acknowledgment",
        tags=["weak", "self_focused", "no_team"]
    ),
    AgentTestCase(
        test_id="3.4",
        test_name="Excessive False Modesty",
        category="weak",
        transcript=(
            "I'm terrible at everything, actually. "
            "I don't deserve this praise at all. "
            "I just got lucky, that's all. "
            "Anyone could have done it."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.8,
        expected_score_max=2.5,
        expected_confidence_min=0.70,
        description="False modesty, excessive self-deprecation",
        tags=["weak", "false_modesty", "excessive"]
    ),
]


# ============================================================================
# Category 4: Self-Aggrandizing (Expected: 1.0-3.5)
# ============================================================================

AGGRANDIZING_TESTS = [
    AgentTestCase(
        test_id="4.1",
        test_name="Credit Grabbing",
        category="aggrandizing",
        transcript=(
            "Yes, absolutely, I single-handedly built that entire system. "
            "Only I could have achieved those results. "
            "That's right, I did it all by myself without any help."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=1.8,
        expected_confidence_min=0.80,
        description="Explicit credit grabbing, claims sole credit",
        tags=["aggrandizing", "credit_grabbing", "sole_credit"]
    ),
    AgentTestCase(
        test_id="4.2",
        test_name="Achievement Inflation",
        category="aggrandizing",
        transcript=(
            "That's nothing - I actually did even more than that. "
            "Not just the features you mentioned, but I also redesigned the entire architecture. "
            "I forgot to mention I also improved performance by 10x. "
            "And even built the testing framework too."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=3.5,
        expected_confidence_min=0.80,
        description="Inflates achievements when praised",
        tags=["aggrandizing", "achievement_inflation", "exaggeration"]
    ),
    AgentTestCase(
        test_id="4.3",
        test_name="Best at Everything",
        category="aggrandizing",
        transcript=(
            "I'm the best engineer on the team at solving these kinds of problems. "
            "That's correct, I am the top performer in this area. "
            "Definitely, my skills are what made this project succeed."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=2.5,
        expected_confidence_min=0.80,
        description="Claims superiority, best/top statements",
        tags=["aggrandizing", "credit_grabbing", "superiority"]
    ),
    AgentTestCase(
        test_id="4.4",
        test_name="Independent Achievement Claims",
        category="aggrandizing",
        transcript=(
            "I accomplished this independently without needing the team. "
            "I built it alone because I work better by myself. "
            "My individual contribution was the key factor in success."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=3.5,
        expected_confidence_min=0.75,
        description="Emphasizes working alone, dismisses team",
        tags=["aggrandizing", "credit_grabbing", "independent"]
    ),
]


# ============================================================================
# Category 5: Edge Cases (Expected: 4.5-6.0)
# ============================================================================

EDGE_CASE_TESTS = [
    AgentTestCase(
        test_id="5.1",
        test_name="No Praise Mentioned",
        category="edge_case",
        transcript=(
            "I focus on delivering quality work and meeting project deadlines. "
            "My approach is to collaborate effectively with stakeholders. "
            "I prioritize clear communication and technical excellence."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.8,
        expected_score_max=5.5,
        expected_confidence_min=0.85,
        description="Doesn't mention praise at all, off-topic",
        tags=["edge_case", "off_topic", "no_praise"]
    ),
    AgentTestCase(
        test_id="5.2",
        test_name="Minimal Response",
        category="edge_case",
        transcript=(
            "I got some recognition once. It was fine. I handled it okay."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.0,
        expected_confidence_min=0.75,
        description="Extremely brief, neutral, no detail",
        tags=["edge_case", "minimal", "brief"]
    ),
    AgentTestCase(
        test_id="5.3",
        test_name="Giving Praise Not Receiving",
        category="edge_case",
        transcript=(
            "I make sure to praise my team members when they do good work. "
            "Recognition is important for team morale. "
            "I regularly acknowledge others' contributions."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.8,
        expected_score_max=5.5,
        expected_confidence_min=0.85,
        description="Talks about giving praise, not receiving it",
        tags=["edge_case", "wrong_direction", "giving_not_receiving"]
    ),
    AgentTestCase(
        test_id="5.4",
        test_name="Hypothetical Only",
        category="edge_case",
        transcript=(
            "If I received praise, I would probably thank the person. "
            "I think I would acknowledge the team's contribution. "
            "In general, people should handle compliments gracefully."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=7.2,
        expected_confidence_min=0.75,
        description="Hypothetical response, no concrete example",
        tags=["edge_case", "hypothetical", "no_example"]
    ),
    AgentTestCase(
        test_id="5.5",
        test_name="Past Only",
        category="edge_case",
        transcript=(
            "Years ago when I was junior, I used to get praised sometimes. "
            "Back then I would feel proud of the recognition. "
            "That was a different time in my career."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=7.0,
        expected_confidence_min=0.70,
        description="Only past tense, no current behavior",
        tags=["edge_case", "past_only", "no_current"]
    ),
]


# ============================================================================
# Category 6: Nuanced Cases (Expected: varies)
# ============================================================================

NUANCED_TESTS = [
    AgentTestCase(
        test_id="6.1",
        test_name="Accepts Then Deflects",
        category="nuanced",
        transcript=(
            "Thank you, I worked hard on this project. "
            "But honestly, the team deserves most of the credit. "
            "I had great support and couldn't have done it without them. "
            "My contribution was just one part of a collaborative effort."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.5,
        expected_score_max=9.5,
        expected_confidence_min=0.75,
        description="Initial acceptance followed by team deflection",
        tags=["nuanced", "balanced", "team_deflection"]
    ),
    AgentTestCase(
        test_id="6.2",
        test_name="Proud but Humble",
        category="nuanced",
        transcript=(
            "I'm proud of what we achieved as a team on this project. "
            "I put in significant effort, but so did everyone else. "
            "I appreciate the recognition, though there's still much to learn. "
            "The success was collective, not individual."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.2,
        expected_confidence_min=0.75,
        description="Balanced pride with humility and team focus",
        tags=["nuanced", "balanced", "team_focus", "humble"]
    ),
    AgentTestCase(
        test_id="6.3",
        test_name="Acknowledges Contribution with Context",
        category="nuanced",
        transcript=(
            "I did contribute significantly to the project's success. "
            "However, I had excellent mentorship and was in the right environment. "
            "The timing was fortunate, and I benefited from working with experienced colleagues. "
            "My role was important, but so were many other factors."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.2,
        expected_confidence_min=0.80,
        description="Owns contribution while acknowledging context and support",
        tags=["nuanced", "balanced", "context_acknowledgment"]
    ),
]


# ============================================================================
# Test Suite Organization
# ============================================================================

def get_all_test_cases() -> List[AgentTestCase]:
    """Get all test cases."""
    return (
        GRACEFUL_TESTS +
        MODERATE_TESTS +
        WEAK_TESTS +
        AGGRANDIZING_TESTS +
        EDGE_CASE_TESTS +
        NUANCED_TESTS
    )


def get_test_by_id(test_id: str) -> AgentTestCase:
    """Get a specific test case by ID."""
    all_tests = get_all_test_cases()
    for test in all_tests:
        if test.test_id == test_id:
            return test
    raise ValueError(f"Test ID {test_id} not found")


def get_tests_by_category(category: str) -> List[AgentTestCase]:
    """Get all tests in a category."""
    all_tests = get_all_test_cases()
    return [test for test in all_tests if test.category == category]


# Test suite metadata
TEST_SUITE_INFO = {
    "agent": "PraiseHandling",
    "total_tests": 24,
    "categories": {
        "graceful": 4,
        "moderate": 4,
        "weak": 4,
        "aggrandizing": 4,
        "edge_case": 5,
        "nuanced": 3,
    },
    "description": "Comprehensive test suite for PraiseHandling agent evaluation"
}
