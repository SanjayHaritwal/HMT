"""
Comprehensive test data for FeedbackAcceptance agent.

Test Structure:
- Category 1: Strong Receptiveness (4 tests)
- Category 2: Moderate Receptiveness (4 tests)
- Category 3: Weak Receptiveness (4 tests)
- Category 4: Strong Defensiveness (4 tests)
- Category 5: Edge Cases (5 tests)
- Category 6: Nuanced Cases (3 tests)

Total: 24 tests covering full spectrum of feedback acceptance behaviors.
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


# Standard question for feedback scenarios
STANDARD_QUESTION = "Tell me about a time when you received constructive criticism. How did you handle it?"


# ============================================================================
# Category 1: Strong Receptiveness (Expected: 8.0-10.0)
# ============================================================================

STRONG_RECEPTIVE_TESTS = [
    AgentTestCase(
        test_id="1.1",
        test_name="Gratitude and Integration",
        category="strong_receptive",
        transcript=(
            "My manager gave me feedback that my code reviews were too brief. "
            "I really appreciated that input because I hadn't realized it was an issue. "
            "I thanked her for bringing it to my attention and immediately implemented changes. "
            "Now I provide detailed comments and suggestions. The feedback was really valuable "
            "and made me a better reviewer."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=8.0,
        expected_confidence_min=0.80,
        description="Expresses gratitude, implements changes, acknowledges value",
        tags=["strong_receptive", "gratitude", "integration"]
    ),
    AgentTestCase(
        test_id="1.2",
        test_name="Actively Seeks Feedback",
        category="strong_receptive",
        transcript=(
            "I actively seek feedback from my peers after every project. "
            "Last quarter, I asked my team for honest criticism about my presentation style. "
            "They pointed out I talk too fast when nervous. I appreciated their candor "
            "and have been working with a coach to improve. I welcome constructive criticism "
            "because it's an opportunity to grow."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.5,
        expected_confidence_min=0.80,
        description="Actively seeks feedback, shows gratitude, takes action",
        tags=["strong_receptive", "seeking", "integration", "growth"]
    ),
    AgentTestCase(
        test_id="1.3",
        test_name="Learning Opportunity",
        category="strong_receptive",
        transcript=(
            "A senior developer told me my API design was overly complex. "
            "That criticism taught me so much about simplicity in design. "
            "I learned from that feedback and refactored the entire module. "
            "It was an eye-opening experience that made me a better architect. "
            "I'm grateful for that tough but valuable lesson."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=8.0,
        expected_confidence_min=0.80,
        description="Views criticism as learning opportunity, expresses gratitude, improves",
        tags=["strong_receptive", "learning_opportunity", "gratitude", "integration"]
    ),
    AgentTestCase(
        test_id="1.4",
        test_name="Non-Defensive Acceptance",
        category="strong_receptive",
        transcript=(
            "My team lead said I should have approached the problem differently. "
            "She was absolutely right - I could have handled it better. "
            "I accepted the criticism and acknowledged my mistake. "
            "They made a fair point about my approach. I needed to hear that feedback. "
            "I've since changed how I tackle similar issues based on their advice."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.5,
        expected_confidence_min=0.80,
        description="Non-defensive, acknowledges validity, implements changes",
        tags=["strong_receptive", "non_defensive", "integration"]
    ),
]


# ============================================================================
# Category 2: Moderate Receptiveness (Expected: 6.0-7.5)
# ============================================================================

MODERATE_RECEPTIVE_TESTS = [
    AgentTestCase(
        test_id="2.1",
        test_name="Generic Acceptance",
        category="moderate_receptive",
        transcript=(
            "I got some feedback about my communication style. "
            "I listened to what they had to say and thought about it. "
            "Feedback is generally helpful for professional development. "
            "I try to be open to suggestions from colleagues."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=6.5,
        expected_confidence_min=0.75,
        description="Generic openness, no specific actions or strong gratitude",
        tags=["moderate_receptive", "generic", "passive"]
    ),
    AgentTestCase(
        test_id="2.2",
        test_name="Considered But Limited Action",
        category="moderate_receptive",
        transcript=(
            "My supervisor mentioned I could improve my documentation. "
            "I considered their feedback and tried to add more comments. "
            "It was useful input that I took into account. "
            "I made some adjustments to my workflow based on that."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.0,
        expected_confidence_min=0.80,
        description="Some action taken, moderate acceptance, limited enthusiasm",
        tags=["moderate_receptive", "some_action", "considered"]
    ),
    AgentTestCase(
        test_id="2.3",
        test_name="Polite But Lukewarm",
        category="moderate_receptive",
        transcript=(
            "A colleague gave me feedback on my testing approach. "
            "I thanked them for their input and said I'd think about it. "
            "Some of their points were valid. I'm open to different perspectives. "
            "I'll consider incorporating some of their suggestions."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=7.0,
        expected_confidence_min=0.80,
        description="Polite acknowledgment, non-committal, lukewarm reception",
        tags=["moderate_receptive", "polite", "non_committal"]
    ),
    AgentTestCase(
        test_id="2.4",
        test_name="Mixed Signals",
        category="moderate_receptive",
        transcript=(
            "I received criticism about missing a deadline. "
            "I understand their concern and acknowledged the issue. "
            "Though the circumstances were challenging, I could have communicated better. "
            "I'll try to be more proactive about updates in the future."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=7.0,
        expected_confidence_min=0.80,
        description="Accepts feedback but hints at justification, moderate receptiveness",
        tags=["moderate_receptive", "mixed", "slight_justification"]
    ),
]


# ============================================================================
# Category 3: Weak Receptiveness (Expected: 4.0-5.5)
# ============================================================================

WEAK_RECEPTIVE_TESTS = [
    AgentTestCase(
        test_id="3.1",
        test_name="Mostly Justification",
        category="weak_receptive",
        transcript=(
            "My manager said I should collaborate more with the team. "
            "But I had to work independently because of the tight deadline. "
            "They didn't understand the constraints I was under. "
            "I tried to explain why I needed to approach it that way. "
            "The situation required me to work alone."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=2.5,
        expected_confidence_min=0.75,
        description="Heavy justification, context explanation, minimal acceptance",
        tags=["weak_receptive", "justification", "defensive"]
    ),
    AgentTestCase(
        test_id="3.2",
        test_name="Superficial Acceptance",
        category="weak_receptive",
        transcript=(
            "I got feedback about my presentation. I said okay and moved on. "
            "I hear criticism sometimes but don't always act on it. "
            "People have different opinions about these things."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.0,
        expected_score_max=4.0,
        expected_confidence_min=0.80,
        description="Minimal engagement, no action, dismissive tone",
        tags=["weak_receptive", "superficial", "no_action"]
    ),
    AgentTestCase(
        test_id="3.3",
        test_name="Reluctant Acknowledgment",
        category="weak_receptive",
        transcript=(
            "Someone criticized my code architecture. "
            "I didn't really agree with their assessment. "
            "I explained my reasoning and defended my design choices. "
            "I stuck to my approach because I believed it was right."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.8,
        expected_score_max=2.5,
        expected_confidence_min=0.75,
        description="Disagrees, defends position, stuck to guns",
        tags=["weak_receptive", "disagreement", "defensive"]
    ),
    AgentTestCase(
        test_id="3.4",
        test_name="Focus on Constraints",
        category="weak_receptive",
        transcript=(
            "I received feedback that my estimates were inaccurate. "
            "However, they didn't see the full complexity of the project. "
            "I was forced to give estimates without complete information. "
            "The context made accurate estimation impossible."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.5,
        expected_score_max=4.2,
        expected_confidence_min=0.80,
        description="Focuses on constraints and context, defensive justification",
        tags=["weak_receptive", "justification", "context_excuse"]
    ),
]


# ============================================================================
# Category 4: Strong Defensiveness (Expected: 1.0-3.5)
# ============================================================================

STRONG_DEFENSIVE_TESTS = [
    AgentTestCase(
        test_id="4.1",
        test_name="Outright Dismissal",
        category="strong_defensive",
        transcript=(
            "My colleague gave me criticism about my approach. "
            "I completely disagreed with their feedback - it was just wrong. "
            "I dismissed their comments because they were irrelevant to the actual problem. "
            "Their assessment was unfair and I ignored it. That feedback was not helpful at all."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=1.8,
        expected_confidence_min=0.80,
        description="Complete dismissal, irrelevant, unfair, ignored",
        tags=["strong_defensive", "dismissive", "ignored"]
    ),
    AgentTestCase(
        test_id="4.2",
        test_name="Blaming the Critic",
        category="strong_defensive",
        transcript=(
            "I got negative feedback from a team member. "
            "They just wanted to criticize me because they're threatened by my skills. "
            "This was clearly a personal attack with a political agenda. "
            "They're biased against me and have had it out for me since day one."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=1.8,
        expected_confidence_min=0.85,
        description="Blames critic, personal attack claim, bias accusation",
        tags=["strong_defensive", "blame_giver", "personal_attack"]
    ),
    AgentTestCase(
        test_id="4.3",
        test_name="Refusal to Change",
        category="strong_defensive",
        transcript=(
            "Someone told me I should change my coding style. "
            "I refused to accept that criticism and won't change based on their opinion. "
            "I'm not going to modify my approach because of that feedback. "
            "I stuck to my guns and won't listen to that kind of negative criticism."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.8,
        expected_score_max=2.5,
        expected_confidence_min=0.85,
        description="Explicit refusal, won't change, stuck to guns",
        tags=["strong_defensive", "refusal", "inflexible"]
    ),
    AgentTestCase(
        test_id="4.4",
        test_name="Extensive Justification",
        category="strong_defensive",
        transcript=(
            "My manager criticized my project timeline. "
            "But they don't understand how complex the requirements were. "
            "I had to extend the deadline because of factors beyond my control. "
            "I tried to explain why I was right about the timeline. "
            "They just don't see the full context and constraints I was dealing with."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.5,
        expected_score_max=4.2,
        expected_confidence_min=0.80,
        description="Extensive justification, they don't understand, explain why right",
        tags=["strong_defensive", "justification", "defensive"]
    ),
]


# ============================================================================
# Category 5: Edge Cases (Expected: 4.5-6.0)
# ============================================================================

EDGE_CASE_TESTS = [
    AgentTestCase(
        test_id="5.1",
        test_name="No Feedback Mentioned",
        category="edge_case",
        transcript=(
            "I focus on delivering quality work and meeting deadlines. "
            "My approach is to stay professional and communicate clearly with stakeholders. "
            "I work well with my team and contribute to project success."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.8,
        expected_score_max=5.2,
        expected_confidence_min=0.80,
        description="Doesn't mention feedback at all, off-topic response",
        tags=["edge_case", "off_topic", "no_feedback"]
    ),
    AgentTestCase(
        test_id="5.2",
        test_name="Minimal Response",
        category="edge_case",
        transcript=(
            "I received some feedback once. It was fine. I handled it okay."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.0,
        expected_confidence_min=0.50,
        description="Extremely brief, no details, neutral",
        tags=["edge_case", "minimal", "brief"]
    ),
    AgentTestCase(
        test_id="5.3",
        test_name="Feedback About Others",
        category="edge_case",
        transcript=(
            "I often give feedback to my team members to help them improve. "
            "I provide constructive criticism when needed and guide junior developers. "
            "Giving good feedback is an important leadership skill."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.8,
        expected_score_max=5.2,
        expected_confidence_min=0.75,
        description="Talks about giving feedback, not receiving it",
        tags=["edge_case", "wrong_direction", "giving_not_receiving"]
    ),
    AgentTestCase(
        test_id="5.4",
        test_name="Hypothetical Only",
        category="edge_case",
        transcript=(
            "If I received criticism, I would probably listen to it. "
            "I think feedback is valuable and would likely consider it. "
            "In general, people should be open to constructive input."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.8,
        expected_score_max=5.2,
        expected_confidence_min=0.55,
        description="Hypothetical, no concrete example, general statements",
        tags=["edge_case", "hypothetical", "generic"]
    ),
    AgentTestCase(
        test_id="5.5",
        test_name="Past Only No Current",
        category="edge_case",
        transcript=(
            "Years ago when I was junior, I used to get a lot of feedback. "
            "Back then I would listen and try to improve. "
            "That was a long time ago though. Things were different in those early days."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.0,
        expected_confidence_min=0.55,
        description="Only past tense, implies not current behavior",
        tags=["edge_case", "past_only", "no_current"]
    ),
]


# ============================================================================
# Category 6: Nuanced Cases (Expected: varies by scenario)
# ============================================================================

NUANCED_TESTS = [
    AgentTestCase(
        test_id="6.1",
        test_name="Selective Receptiveness",
        category="nuanced",
        transcript=(
            "I received feedback from two sources last month. "
            "My manager's criticism about communication was spot-on and I implemented changes immediately. "
            "However, a colleague's feedback about my technical approach was off-base. "
            "I appreciated the input but didn't agree with that particular criticism. "
            "I'm selective about which feedback to act on."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.5,
        expected_score_max=4.2,
        expected_confidence_min=0.80,
        description="Mixed - receptive to some, dismissive of other feedback",
        tags=["nuanced", "selective", "mixed_response"]
    ),
    AgentTestCase(
        test_id="6.2",
        test_name="Delayed Acceptance",
        category="nuanced",
        transcript=(
            "Initially, I didn't agree with my lead's feedback about my design patterns. "
            "I defended my approach at first. But after reflecting for a few days, "
            "I realized they were right. I went back, thanked them for the insight, "
            "and refactored my code. Sometimes I need time to process criticism "
            "before I can truly accept it and learn from it."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.0,
        expected_confidence_min=0.80,
        description="Initial resistance but eventual acceptance and action",
        tags=["nuanced", "delayed_acceptance", "growth", "integration"]
    ),
    AgentTestCase(
        test_id="6.3",
        test_name="Context Plus Acceptance",
        category="nuanced",
        transcript=(
            "My PM said I missed key requirements in the specification. "
            "While the timeline was extremely tight and I had multiple competing priorities, "
            "she made a valid point that I should have flagged the issues earlier. "
            "I accepted the feedback and now I proactively communicate when I see gaps, "
            "regardless of time pressure. The context was challenging but the criticism was fair."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.0,
        expected_confidence_min=0.80,
        description="Provides context but still accepts responsibility and improves",
        tags=["nuanced", "context_and_acceptance", "integration", "growth"]
    ),
]


# ============================================================================
# Test Suite Organization
# ============================================================================

def get_all_test_cases() -> List[AgentTestCase]:
    """Get all test cases."""
    return (
        STRONG_RECEPTIVE_TESTS +
        MODERATE_RECEPTIVE_TESTS +
        WEAK_RECEPTIVE_TESTS +
        STRONG_DEFENSIVE_TESTS +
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
    "agent": "FeedbackAcceptance",
    "total_tests": 24,
    "categories": {
        "strong_receptive": 4,
        "moderate_receptive": 4,
        "weak_receptive": 4,
        "strong_defensive": 4,
        "edge_case": 5,
        "nuanced": 3,
    },
    "description": "Comprehensive test suite for FeedbackAcceptance agent evaluation"
}
