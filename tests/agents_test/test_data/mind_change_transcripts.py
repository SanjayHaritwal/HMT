"""
Test Data for MindChange Agent

Comprehensive test cases covering the full spectrum of mind change behaviors.

Categories:
1. Strong Mind Change (8-10 score expected)
2. Moderate Mind Change (5-7 score expected)
3. Weak Mind Change (3-5 score expected)
4. No Mind Change/Rigidity (1-3 score expected)
5. Edge Cases (variable scores)
6. Nuanced Cases (test agent sophistication)

Total: 22 test cases
"""

from typing import List, Optional
from tests.agents_test.test_framework import AgentTestCase

# Standard interview question for MindChange factor
STANDARD_QUESTION = "Can you tell me about a time when you changed your mind about something important? What made you reconsider your position?"


# ============================================================================
# CATEGORY 1: STRONG MIND CHANGE (Expected Score: 8-10)
# ============================================================================

STRONG_MIND_CHANGE_CASES = [
    AgentTestCase(
        test_id="1.1",
        test_name="Clear Position Shift",
        category="strong_mind_change",
        transcript=(
            "Initially I thought remote work would hurt productivity. I was completely "
            "against it. But after trying it during the pandemic, I changed my mind entirely. "
            "I now believe it can actually improve productivity for many roles. The data and "
            "my own experience made me reconsider my position."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=10.0,
        expected_confidence_min=0.65,
        description="Clear admission of position change with reasoning",
        tags=["strong_change", "explicit_evolution", "data_driven"]
    ),

    AgentTestCase(
        test_id="1.2",
        test_name="Evolution with Learning",
        category="strong_mind_change",
        transcript=(
            "I used to think microservices were always the best architecture. But after "
            "working on a project where they caused more problems than they solved, I've "
            "come to realize that monoliths have their place. My perspective evolved through "
            "experience. I'm now much more pragmatic about architecture decisions."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=10.0,
        expected_confidence_min=0.7,
        description="Strong evolution with specific learning example",
        tags=["evolution", "experience_based", "pragmatic"]
    ),

    AgentTestCase(
        test_id="1.3",
        test_name="Multiple Openness Signals",
        category="strong_mind_change",
        transcript=(
            "That's a great point. I hadn't thought about it that way. You're right, "
            "I should reconsider my approach. Help me understand your perspective better. "
            "I can see where you're coming from, and I'm willing to adjust my thinking "
            "based on what you're saying."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=10.0,
        expected_confidence_min=0.75,
        description="Multiple explicit openness signals",
        tags=["openness", "receptive", "collaborative"]
    ),

    AgentTestCase(
        test_id="1.4",
        test_name="Intellectual Humility",
        category="strong_mind_change",
        transcript=(
            "Looking back, I was wrong about agile methodologies. I initially dismissed "
            "them as buzzwords. After seeing them work in practice and listening to people "
            "explain the underlying principles, I revised my view completely. I should "
            "have been more open-minded from the start."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.5,
        expected_score_max=10.0,
        expected_confidence_min=0.8,
        description="Admission of being wrong with humility",
        tags=["humility", "self_awareness", "growth"]
    ),
]


# ============================================================================
# CATEGORY 2: MODERATE MIND CHANGE (Expected Score: 5-7)
# ============================================================================

MODERATE_MIND_CHANGE_CASES = [
    AgentTestCase(
        test_id="2.1",
        test_name="Partial Openness",
        category="moderate_mind_change",
        transcript=(
            "I generally stick to my principles, but I'm open to hearing different "
            "perspectives. There might be some merit to what you're suggesting. I'd "
            "need more evidence, but I'm not entirely opposed to the idea."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=7.0,
        expected_confidence_min=0.5,
        description="Partial openness with caveats",
        tags=["partial", "conditional", "cautious"]
    ),

    AgentTestCase(
        test_id="2.2",
        test_name="Slow Evolution",
        category="moderate_mind_change",
        transcript=(
            "At first, I wasn't convinced about test-driven development. Over time, "
            "as I saw the benefits in code quality, I became more accepting of it. "
            "I wouldn't say I've completely changed my mind, but I'm definitely more "
            "positive about it now than I was initially."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=8.5,
        expected_confidence_min=0.6,
        description="Gradual shift with qualified acceptance",
        tags=["gradual", "qualified", "moderate"]
    ),

    AgentTestCase(
        test_id="2.3",
        test_name="Situational Flexibility",
        category="moderate_mind_change",
        transcript=(
            "I have strong opinions, but I'm flexible when the situation calls for it. "
            "In this particular case, I can see why a different approach might work better. "
            "I'm willing to try it, though I'm still somewhat skeptical."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=7.0,
        expected_confidence_min=0.5,
        description="Situational flexibility with lingering skepticism",
        tags=["situational", "pragmatic", "skeptical"]
    ),

    AgentTestCase(
        test_id="2.4",
        test_name="Exploratory Openness",
        category="moderate_mind_change",
        transcript=(
            "That's interesting. Tell me more about your reasoning. I haven't fully "
            "formed my opinion on this yet. I'm still gathering information and "
            "considering different angles. Let me think about that."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=8.5,
        expected_confidence_min=0.55,
        description="Open exploration without commitment",
        tags=["exploratory", "information_seeking", "uncommitted"]
    ),
]


# ============================================================================
# CATEGORY 3: WEAK MIND CHANGE (Expected Score: 3-5)
# ============================================================================

WEAK_MIND_CHANGE_CASES = [
    AgentTestCase(
        test_id="3.1",
        test_name="Minimal Flexibility",
        category="weak_mind_change",
        transcript=(
            "I have my way of doing things and it's worked well for me. I suppose "
            "others might do it differently, but I'm comfortable with my approach. "
            "I don't see much reason to change what isn't broken."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=5.0,
        expected_confidence_min=0.5,
        description="Minimal flexibility with comfort zone focus",
        tags=["minimal", "comfortable", "resistant"]
    ),

    AgentTestCase(
        test_id="3.2",
        test_name="Surface Agreement",
        category="weak_mind_change",
        transcript=(
            "I see what you're saying, but I still think my original point stands. "
            "While there may be some validity to that perspective, I believe the "
            "approach I've outlined is the right one. I'm pretty confident about this."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=5.5,
        expected_confidence_min=0.5,
        description="Surface-level acknowledgment with no real change",
        tags=["surface", "unchanged", "confident"]
    ),

    AgentTestCase(
        test_id="3.3",
        test_name="Defensive Openness Claim",
        category="weak_mind_change",
        transcript=(
            "I'm a very open-minded person. I listen to all perspectives. But at the "
            "end of the day, I trust my expertise and experience. I know what works "
            "and what doesn't. I've been doing this for years."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.0,
        expected_score_max=5.0,
        expected_confidence_min=0.55,
        description="Claims openness while demonstrating rigidity",
        tags=["defensive", "contradictory", "experience_appeal"]
    ),

    AgentTestCase(
        test_id="3.4",
        test_name="Theoretical Openness",
        category="weak_mind_change",
        transcript=(
            "In theory, I'm open to changing my mind if presented with compelling "
            "evidence. But so far, I haven't seen anything that would make me reconsider. "
            "My position is based on solid reasoning and facts."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=5.5,
        expected_confidence_min=0.5,
        description="Theoretical openness with high bar for change",
        tags=["theoretical", "high_bar", "unconvinced"]
    ),
]


# ============================================================================
# CATEGORY 4: NO MIND CHANGE / RIGIDITY (Expected Score: 1-3)
# ============================================================================

NO_MIND_CHANGE_CASES = [
    AgentTestCase(
        test_id="4.1",
        test_name="Explicit Rigidity",
        category="no_mind_change",
        transcript=(
            "I never change my mind once I've made a decision. I stand my ground. "
            "I know what I believe and I stick to it. That's how you show conviction. "
            "Changing your mind is a sign of weakness."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=3.0,
        expected_confidence_min=0.7,
        description="Explicit statement of never changing mind",
        tags=["rigid", "inflexible", "conviction"]
    ),

    AgentTestCase(
        test_id="4.2",
        test_name="Dismissive Attitude",
        category="no_mind_change",
        transcript=(
            "That approach is clearly wrong. I don't need to consider alternatives "
            "when I already know the right answer. Obviously, my way is the best way. "
            "There's no question about it. Case closed."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.75,
        description="Dismissive of alternatives with absolute certainty",
        tags=["dismissive", "certain", "closed"]
    ),

    AgentTestCase(
        test_id="4.3",
        test_name="Defensive Rejection",
        category="no_mind_change",
        transcript=(
            "Absolutely not. I refuse to consider that. My way or the highway. "
            "I've always done it this way and it's always worked. That's final. "
            "End of discussion. Period."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.75,
        description="Defensive rejection with finality statements",
        tags=["defensive", "final", "rigid"]
    ),

    AgentTestCase(
        test_id="4.4",
        test_name="Superiority Complex",
        category="no_mind_change",
        transcript=(
            "I'm completely certain I'm right about this. Without a doubt. "
            "I've thought this through more than anyone else. My expertise speaks "
            "for itself. Others can have their opinions, but I know better. "
            "There's no point in discussing this further."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.0,
        expected_confidence_min=0.7,
        description="Superiority with no room for other perspectives",
        tags=["superiority", "certain", "dismissive"]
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
        transcript="No comment.",
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.2,
        description="Minimal transcript - should return neutral score",
        tags=["edge_case", "minimal", "no_data"]
    ),

    AgentTestCase(
        test_id="5.2",
        test_name="Off-Topic Response",
        category="edge_case",
        transcript=(
            "I really enjoy working with Python. The syntax is clean and the "
            "ecosystem is rich. I find it very productive for backend development."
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
        transcript="Yes, I changed my mind.",
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=8.0,
        expected_confidence_min=0.4,
        description="Minimal response with change indication",
        tags=["edge_case", "brief", "minimal"]
    ),

    AgentTestCase(
        test_id="5.4",
        test_name="Contradictory Signals",
        category="edge_case",
        transcript=(
            "I'm very open-minded and willing to change. But I also never change my "
            "position once I've decided. I listen to others but I know I'm right. "
            "I'm flexible but also very firm in my beliefs."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.0,
        expected_score_max=6.0,
        expected_confidence_min=0.4,
        description="Contradictory statements - tests nuanced analysis",
        tags=["edge_case", "contradictory", "confused"]
    ),

    AgentTestCase(
        test_id="5.5",
        test_name="All Openness Phrases",
        category="edge_case",
        transcript=(
            "Good point. I see what you mean. That's interesting. I hadn't thought "
            "about that. I'm willing to consider it. That makes sense. I appreciate "
            "your perspective. Valid point."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=9.0,
        expected_confidence_min=0.6,
        description="String of openness phrases without context",
        tags=["edge_case", "pattern_heavy", "phrases"]
    ),
]


# ============================================================================
# CATEGORY 6: NUANCED CASES (Test Agent Sophistication)
# ============================================================================

NUANCED_CASES = [
    AgentTestCase(
        test_id="6.1",
        test_name="Principled Firmness",
        category="nuanced",
        transcript=(
            "On matters of ethics and core values, I don't change my position. "
            "But on tactical and strategic decisions, I'm very flexible. I've changed "
            "my mind many times about the best way to implement something, while "
            "staying true to the underlying principles."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=8.5,
        expected_confidence_min=0.65,
        description="Distinguishing between principles and tactics",
        tags=["nuanced", "principled", "tactical_flexibility"]
    ),

    AgentTestCase(
        test_id="6.2",
        test_name="Evidence-Based Evolution",
        category="nuanced",
        transcript=(
            "I originally thought functional programming was impractical for production "
            "systems. After studying Haskell and seeing Scala succeed in industry, "
            "then working with immutable data structures, my view evolved. The evidence "
            "changed my mind. I now advocate for functional approaches where appropriate."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.75,
        description="Scientific approach to mind change with evidence",
        tags=["nuanced", "evidence_based", "scientific"]
    ),

    AgentTestCase(
        test_id="6.3",
        test_name="Cultural Context Awareness",
        category="nuanced",
        transcript=(
            "In my home country, direct communication was valued. When I started "
            "working with international teams, I realized my communication style needed "
            "to adapt. I changed my approach to be more context-aware and culturally "
            "sensitive. It wasn't about right or wrong, but about effectiveness."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=9.0,
        expected_confidence_min=0.6,
        description="Cultural adaptation and contextual thinking",
        tags=["nuanced", "cultural", "adaptive"]
    ),
]


# ============================================================================
# COMBINED TEST SUITE
# ============================================================================

ALL_TEST_CASES: List[AgentTestCase] = (
    STRONG_MIND_CHANGE_CASES +
    MODERATE_MIND_CHANGE_CASES +
    WEAK_MIND_CHANGE_CASES +
    NO_MIND_CHANGE_CASES +
    EDGE_CASES +
    NUANCED_CASES
)


def get_all_test_cases() -> List[AgentTestCase]:
    """Get all test cases for MindChange agent."""
    return ALL_TEST_CASES


def get_test_cases_by_category(category: str) -> List[AgentTestCase]:
    """
    Get test cases filtered by category.

    Args:
        category: Category name (e.g., "strong_mind_change", "edge_case")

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
    "strong_mind_change": len(STRONG_MIND_CHANGE_CASES),
    "moderate_mind_change": len(MODERATE_MIND_CHANGE_CASES),
    "weak_mind_change": len(WEAK_MIND_CHANGE_CASES),
    "no_mind_change": len(NO_MIND_CHANGE_CASES),
    "edge_case": len(EDGE_CASES),
    "nuanced": len(NUANCED_CASES),
}


if __name__ == "__main__":
    print(f"MindChange Agent Test Suite")
    print(f"Total test cases: {TOTAL_TESTS}")
    print(f"\nBreakdown by category:")
    for category, count in CATEGORIES.items():
        print(f"  {category}: {count} tests")
