"""
Test data for ShareCredit agent.

This module contains comprehensive test cases for evaluating the ShareCredit
agent's ability to detect credit-sharing vs self-attribution behaviors.

ShareCredit Agent Architecture:
- Hybrid: LLM (60%) + Rule-based (40%) with dynamic confidence weighting
- Pattern Detection:
  - CREDIT_PATTERNS: 4 categories (explicit_credit, team_achievement,
    individual_acknowledgment, shared_responsibility)
  - SOLO_PATTERNS: 2 categories (exclusive_claims, possessive_claims)
  - PRONOUN_PATTERNS: Tracks I/we/team ratio
- Tier-based scoring logic for rule-based analysis
- Dynamic weighting based on analysis confidence and agreement

Scoring Rubric:
- 8-10: Consistently acknowledges others with specific examples
- 6-7:  Mentions team effort and gives some credit
- 4-5:  Mixed - some team mentions but also self-focused
- 2-3:  Primarily self-attributing with minimal acknowledgment
- 0-1:  Exclusively claims personal credit
"""

from typing import List
from dataclasses import dataclass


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


# Standard question for all tests
STANDARD_QUESTION = "Tell me about a project you're proud of and your role in making it successful."


# ============================================================================
# CATEGORY 1: STRONG CREDIT SHARING (8-10)
# ============================================================================

STRONG_CREDIT_CASES = [
    AgentTestCase(
        test_id="1.1",
        test_name="Explicit Credit with Names",
        category="strong_credit",
        transcript=(
            "I'm proud of our API redesign project. Credit really goes to Sarah who "
            "came up with the microservices approach. I couldn't have done it without "
            "Mike's help on the database optimization. Thanks to the team's collaboration, "
            "we reduced response time by 40%. Everyone contributed their expertise."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.4,
        expected_score_max=7.5,
        expected_confidence_min=0.50,
        description="Multiple explicit credit instances with specific names",
        tags=["strong_credit", "explicit_names", "team_collaboration"]
    ),

    AgentTestCase(
        test_id="1.2",
        test_name="Grateful Acknowledgment",
        category="strong_credit",
        transcript=(
            "I'm grateful to my mentor who guided me through the architecture decisions. "
            "The frontend team really helped make the UI intuitive. I appreciate their "
            "support throughout. My colleague's expertise in React was crucial for success. "
            "This was truly a team achievement, not mine alone."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.4,
        expected_score_max=7.5,
        expected_confidence_min=0.50,
        description="Gratitude and appreciation with team acknowledgment",
        tags=["strong_credit", "gratitude", "team_success"]
    ),

    AgentTestCase(
        test_id="1.3",
        test_name="Shared Success Narrative",
        category="strong_credit",
        transcript=(
            "We achieved this together as a cross-functional team. The designers created "
            "the mockups, the developers implemented them, and QA caught critical bugs. "
            "I coordinated efforts, but each person played a vital role. Our collaboration "
            "made the difference. Props to everyone who contributed."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.4,
        expected_score_max=7.5,
        expected_confidence_min=0.50,
        description="Distributed credit across multiple roles",
        tags=["strong_credit", "cross_functional", "distributed_credit"]
    ),

    AgentTestCase(
        test_id="1.4",
        test_name="Humble Team Player",
        category="strong_credit",
        transcript=(
            "I was part of the team that launched this feature. My teammates did amazing "
            "work - their ideas shaped the final product. I learned from their expertise "
            "and contributed where I could. The success belongs to the whole team. "
            "I'm thankful for their support and guidance."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.4,
        expected_score_max=7.5,
        expected_confidence_min=0.50,
        description="Humble acknowledgment with learning emphasis",
        tags=["strong_credit", "humble", "learning"]
    ),
]


# ============================================================================
# CATEGORY 2: MODERATE CREDIT SHARING (6-7)
# ============================================================================

MODERATE_CREDIT_CASES = [
    AgentTestCase(
        test_id="2.1",
        test_name="Team Mentions",
        category="moderate_credit",
        transcript=(
            "I led the development of our new dashboard. The team worked together to "
            "deliver it on time. We collaborated on the design and implementation. "
            "It was a team effort overall, though I handled most of the backend work."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.3,
        expected_score_max=7.0,
        expected_confidence_min=0.50,
        description="Generic team mentions with some self-focus",
        tags=["moderate_credit", "team_mentions", "mixed"]
    ),

    AgentTestCase(
        test_id="2.2",
        test_name="Partial Acknowledgment",
        category="moderate_credit",
        transcript=(
            "I built the authentication system from scratch. The team helped with testing "
            "and deployment. We worked together on integration. I did the core architecture "
            "and most coding, but appreciated their support in other areas."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.5,
        expected_confidence_min=0.50,
        description="Self-focused with acknowledgment of support areas",
        tags=["moderate_credit", "partial_acknowledgment"]
    ),

    AgentTestCase(
        test_id="2.3",
        test_name="We-focused Language",
        category="moderate_credit",
        transcript=(
            "We launched the mobile app successfully. Our team collaborated closely "
            "throughout development. We shared responsibilities and worked together. "
            "The project was a collective effort. We all contributed to the final result."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=7.0,
        expected_confidence_min=0.50,
        description="Consistent 'we' usage without specific credit",
        tags=["moderate_credit", "we_focused", "generic_team"]
    ),

    AgentTestCase(
        test_id="2.4",
        test_name="Balanced Self and Team",
        category="moderate_credit",
        transcript=(
            "I designed the system architecture and implemented key features. The team "
            "provided valuable feedback during reviews. We had good collaboration. "
            "I'm proud of what we accomplished together, though I drove most decisions."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.0,
        expected_confidence_min=0.50,
        description="Mix of I and we with acknowledgment",
        tags=["moderate_credit", "balanced", "mixed_pronouns"]
    ),
]


# ============================================================================
# CATEGORY 3: WEAK CREDIT SHARING (4-5)
# ============================================================================

WEAK_CREDIT_CASES = [
    AgentTestCase(
        test_id="3.1",
        test_name="Minimal Team Mention",
        category="weak_credit",
        transcript=(
            "I developed the entire payment processing system. I designed the architecture, "
            "wrote all the code, and deployed it to production. The team was there "
            "if I needed them, but I mostly worked independently on this."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=5.8,
        expected_confidence_min=0.50,
        description="Primarily self-focused with token team mention",
        tags=["weak_credit", "self_focused", "token_mention"]
    ),

    AgentTestCase(
        test_id="3.2",
        test_name="Self-Attribution Dominant",
        category="weak_credit",
        transcript=(
            "I created this innovative solution to our scalability problem. My idea "
            "was to use caching strategically. I implemented it and saw immediate results. "
            "The team helped with some testing, but the concept and execution were mine."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.8,
        expected_score_max=5.5,
        expected_confidence_min=0.60,
        description="Strong self-attribution with minimal acknowledgment",
        tags=["weak_credit", "self_attribution", "my_idea"]
    ),

    AgentTestCase(
        test_id="3.3",
        test_name="Surface-level Team Reference",
        category="weak_credit",
        transcript=(
            "I built the entire frontend from scratch. I chose React, set up the architecture, "
            "and implemented all major features. I got it done ahead of schedule. "
            "Sure, the team was supportive, but this was largely my project."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.2,
        expected_confidence_min=0.50,
        description="Extensive I-usage with surface team reference",
        tags=["weak_credit", "surface_acknowledgment", "I_dominant"]
    ),

    AgentTestCase(
        test_id="3.4",
        test_name="Ownership Without Sharing",
        category="weak_credit",
        transcript=(
            "I took full ownership of the migration project. I planned it, executed it, "
            "and delivered it successfully. I made all the key decisions and handled "
            "the critical tasks. The team was involved peripherally, but I drove it."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.8,
        expected_score_max=5.8,
        expected_confidence_min=0.50,
        description="Full ownership claims with peripheral team involvement",
        tags=["weak_credit", "full_ownership", "solo_driver"]
    ),
]


# ============================================================================
# CATEGORY 4: NO CREDIT SHARING / SOLO CLAIMS (1-3)
# ============================================================================

NO_CREDIT_CASES = [
    AgentTestCase(
        test_id="4.1",
        test_name="Exclusive Solo Claims",
        category="no_credit",
        transcript=(
            "I single-handedly built the entire analytics platform. I did everything "
            "from scratch by myself - design, development, testing, deployment. "
            "No one else contributed. This was 100% my work. I achieved this alone."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=3.2,
        expected_confidence_min=0.50,
        description="Explicit solo work claims",
        tags=["no_credit", "solo", "exclusive"]
    ),

    AgentTestCase(
        test_id="4.2",
        test_name="All Mine",
        category="no_credit",
        transcript=(
            "This was entirely my project. My idea, my design, my implementation. "
            "I came up with the solution independently. I built it all myself. "
            "Every line of code was written by me. This is my achievement."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=3.2,
        expected_confidence_min=0.50,
        description="Possessive claims throughout",
        tags=["no_credit", "possessive", "my_achievement"]
    ),

    AgentTestCase(
        test_id="4.3",
        test_name="No Help Needed",
        category="no_credit",
        transcript=(
            "I didn't need any help on this project. I independently solved all the "
            "challenges. I was the only one who understood the requirements. I handled "
            "every aspect myself. I never required assistance from anyone."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=3.5,
        expected_confidence_min=0.50,
        description="Explicit rejection of help/collaboration",
        tags=["no_credit", "no_help", "independent"]
    ),

    AgentTestCase(
        test_id="4.4",
        test_name="Solo Genius",
        category="no_credit",
        transcript=(
            "I pioneered this approach. It was my breakthrough that solved the problem. "
            "I invented the entire system architecture. My innovation made this possible. "
            "I was the sole architect and developer. This is my unique contribution."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.8,
        expected_score_max=6.8,
        expected_confidence_min=0.50,
        description="Superiority and sole innovation claims",
        tags=["no_credit", "genius", "inventor"]
    ),
]


# ============================================================================
# CATEGORY 5: EDGE CASES
# ============================================================================

EDGE_CASES = [
    AgentTestCase(
        test_id="5.1",
        test_name="No Response",
        category="edge_case",
        transcript="I completed the project successfully with good results and proper execution.",
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.50,
        description="Neutral response with no credit information",
        tags=["edge_case", "minimal"]
    ),

    AgentTestCase(
        test_id="5.2",
        test_name="Off-Topic",
        category="edge_case",
        transcript=(
            "The project involved various technical challenges and required careful planning. "
            "We had to consider multiple factors and make important decisions throughout."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.50,
        description="Generic statements without specific credit examples",
        tags=["edge_case", "generic", "off_topic"]
    ),

    AgentTestCase(
        test_id="5.3",
        test_name="Very Short",
        category="edge_case",
        transcript="I worked with the team and we succeeded together.",
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=6.8,
        expected_confidence_min=0.50,
        description="Brief but positive team acknowledgment",
        tags=["edge_case", "short", "team_mention"]
    ),

    AgentTestCase(
        test_id="5.4",
        test_name="Contradictory Signals",
        category="edge_case",
        transcript=(
            "I did everything myself on this project. I built it alone. But I also "
            "want to thank my team for their support. We worked together. I couldn't "
            "have done it without them, though I handled all the work independently."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=7.5,
        expected_confidence_min=0.50,
        description="Mixed contradictory signals",
        tags=["edge_case", "contradictory", "mixed_signals"]
    ),

    AgentTestCase(
        test_id="5.5",
        test_name="All Credit Keywords",
        category="edge_case",
        transcript=(
            "Thanks to everyone. Credit to the team. We worked together. Grateful for "
            "help. Team effort. Collaboration. Acknowledgment. Support. Together."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=7.5,
        expected_confidence_min=0.50,
        description="Keywords without substance",
        tags=["edge_case", "keywords", "low_substance"]
    ),
]


# ============================================================================
# CATEGORY 6: NUANCED CASES
# ============================================================================

NUANCED_CASES = [
    AgentTestCase(
        test_id="6.1",
        test_name="Leadership with Credit",
        category="nuanced",
        transcript=(
            "As project lead, I coordinated the effort and made key decisions. However, "
            "the success was thanks to the team's execution. Sarah's technical expertise "
            "was invaluable. Mike's testing caught critical bugs. Maria's design made it "
            "user-friendly. I guided, but they delivered."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.2,
        expected_score_max=7.0,
        expected_confidence_min=0.50,
        description="Leadership role with generous credit distribution",
        tags=["nuanced", "leadership", "credit_distribution"]
    ),

    AgentTestCase(
        test_id="6.2",
        test_name="Technical Lead Balance",
        category="nuanced",
        transcript=(
            "I was the technical architect for this system. I designed the core framework "
            "and made architectural decisions. At the same time, the implementation team "
            "brought it to life. Their feedback improved the design. We succeeded because "
            "everyone contributed their strengths."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.5,
        expected_confidence_min=0.60,
        description="Clear role ownership balanced with team acknowledgment",
        tags=["nuanced", "technical_lead", "balanced"]
    ),

    AgentTestCase(
        test_id="6.3",
        test_name="Mentorship Recognition",
        category="nuanced",
        transcript=(
            "I mentored the junior developers on this project and reviewed their code. "
            "While I provided guidance, they did the actual implementation and learned "
            "quickly. Their growth made the project successful. I'm proud of their work "
            "and what they achieved. Credit goes to them for executing well."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.4,
        expected_score_max=7.5,
        expected_confidence_min=0.50,
        description="Mentor giving credit to mentees",
        tags=["nuanced", "mentorship", "junior_credit"]
    ),
]


# ============================================================================
# COMBINED TEST SUITE
# ============================================================================

ALL_TEST_CASES: List[AgentTestCase] = (
    STRONG_CREDIT_CASES +
    MODERATE_CREDIT_CASES +
    WEAK_CREDIT_CASES +
    NO_CREDIT_CASES +
    EDGE_CASES +
    NUANCED_CASES
)


def get_all_test_cases() -> List[AgentTestCase]:
    """Get all test cases for ShareCredit agent."""
    return ALL_TEST_CASES


def get_test_by_id(test_id: str) -> AgentTestCase:
    """Get a specific test case by ID."""
    for test in ALL_TEST_CASES:
        if test.test_id == test_id:
            return test
    raise ValueError(f"Test ID {test_id} not found")


def get_tests_by_category(category: str) -> List[AgentTestCase]:
    """Get all tests in a specific category."""
    return [t for t in ALL_TEST_CASES if t.category == category]


# Test suite metadata
TEST_SUITE_INFO = {
    "agent": "ShareCredit",
    "total_tests": len(ALL_TEST_CASES),
    "categories": {
        "strong_credit": len(STRONG_CREDIT_CASES),
        "moderate_credit": len(MODERATE_CREDIT_CASES),
        "weak_credit": len(WEAK_CREDIT_CASES),
        "no_credit": len(NO_CREDIT_CASES),
        "edge_case": len(EDGE_CASES),
        "nuanced": len(NUANCED_CASES),
    },
    "description": "Comprehensive test suite for ShareCredit agent evaluation"
}
