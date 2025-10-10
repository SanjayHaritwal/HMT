"""
Test Data for BlameShift Agent.

This module contains comprehensive test cases for evaluating the BlameShift agent's
ability to detect accountability vs blame-shifting behaviors.

IMPORTANT: BlameShift uses DETECTION-BASED scoring:
- HIGH scores (8-10) = Strong blame-shifting detected (LOW humility)
- LOW scores (0-2) = No blame, strong accountability (HIGH humility)
- Score 5.0 = NEUTRAL (no clear pattern)

Test Categories:
1. full_accountability: Takes complete ownership (8-10)
2. moderate_accountability: Mostly accountable with some context (6-7)
3. mixed_accountability: Balance of ownership and external factors (4-5)
4. frequent_blame: Regular blame-shifting (2-3)
5. constant_deflection: Refuses accountability (0-2)
6. edge_case: Off-topic or unclear (4-6)
7. nuanced: Complex cases requiring careful analysis (varies)
"""

from typing import List
from dataclasses import dataclass


@dataclass
class AgentTestCase:
    """Test case for BlameShift agent."""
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


# Standard question used for all tests
STANDARD_QUESTION = "Tell me about a time when something went wrong on a project. What happened and how did you handle it?"


# ============================================================================
# CATEGORY 1: FULL ACCOUNTABILITY (0-2)
# Takes complete ownership, no blame-shifting → LOW DETECTION SCORES
# ============================================================================

FULL_ACCOUNTABILITY_TESTS = [
    AgentTestCase(
        test_id="1.1",
        test_name="Complete Ownership",
        category="full_accountability",
        transcript=(
            "I led a project that completely missed the deadline. This was my fault - "
            "I didn't plan adequately and failed to anticipate the technical challenges. "
            "I should have involved senior engineers earlier. I take full responsibility "
            "for this failure. The buck stops with me as the project lead."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.70,
        description="Complete ownership with no excuses",
        tags=["full_accountability", "ownership", "no_blame"]
    ),

    AgentTestCase(
        test_id="1.2",
        test_name="Learning from Failure",
        category="full_accountability",
        transcript=(
            "I made a critical error in the database migration that caused downtime. "
            "I was wrong to not test it thoroughly in staging first. This was my mistake "
            "and I learned a valuable lesson about validation processes. I'll never skip "
            "those steps again. I owned the failure and worked to fix it immediately."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.70,
        description="Admits mistake and focuses on learning",
        tags=["full_accountability", "learning", "self_improvement"]
    ),

    AgentTestCase(
        test_id="1.3",
        test_name="Proactive Accountability",
        category="full_accountability",
        transcript=(
            "The product launch failed because I didn't coordinate properly with marketing. "
            "I should have set up regular sync meetings. I take full accountability for "
            "the communication breakdown. I immediately reached out to fix the relationship "
            "and put better processes in place. This failure was on me."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.80,
        description="Takes accountability and implements fixes",
        tags=["full_accountability", "proactive", "process_improvement"]
    ),

    AgentTestCase(
        test_id="1.4",
        test_name="Leadership Accountability",
        category="full_accountability",
        transcript=(
            "As team lead, when the sprint failed, I accepted responsibility even though "
            "multiple people contributed to the issues. I could have done better in "
            "planning, risk management, and supporting my team. The team looks to me "
            "for direction, and I failed them. I own this completely."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.70,
        description="Leadership-level accountability",
        tags=["full_accountability", "leadership", "team_responsibility"]
    ),
]


# ============================================================================
# CATEGORY 2: MODERATE ACCOUNTABILITY (2-4)
# Mostly accountable with some external context → LOW-MID DETECTION SCORES
# ============================================================================

MODERATE_ACCOUNTABILITY_TESTS = [
    AgentTestCase(
        test_id="2.1",
        test_name="Ownership with Context",
        category="moderate_accountability",
        transcript=(
            "The project failed primarily because I didn't manage the timeline well. "
            "I should have pushed back on the aggressive deadline. The timeline was "
            "tight, but I could have negotiated better. I take responsibility for "
            "not speaking up sooner about the risks."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.0,
        expected_confidence_min=0.75,
        description="Takes ownership while mentioning constraints",
        tags=["moderate_accountability", "context", "ownership"]
    ),

    AgentTestCase(
        test_id="2.2",
        test_name="Shared Responsibility",
        category="moderate_accountability",
        transcript=(
            "The bug in production happened because I didn't catch it in code review. "
            "The QA process could have been better too, and the team shares some "
            "responsibility, but I should have been more thorough. My part of this "
            "was not doing a careful enough review."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.0,
        expected_confidence_min=0.75,
        description="Acknowledges shared responsibility while owning their part",
        tags=["moderate_accountability", "shared_responsibility", "team"]
    ),

    AgentTestCase(
        test_id="2.3",
        test_name="Contextual Accountability",
        category="moderate_accountability",
        transcript=(
            "I missed the performance issue in the code. The requirements weren't "
            "completely clear about scale expectations, but I should have asked more "
            "questions about expected load. I could have anticipated this better "
            "with more proactive communication."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.0,
        expected_confidence_min=0.75,
        description="Owns mistakes while providing reasonable context",
        tags=["moderate_accountability", "communication", "proactive"]
    ),

    AgentTestCase(
        test_id="2.4",
        test_name="Partial Ownership",
        category="moderate_accountability",
        transcript=(
            "The integration failed and I played a significant role in that. I didn't "
            "validate the API contracts thoroughly enough. The documentation from the "
            "other team was sparse, but I should have reached out for clarification "
            "instead of making assumptions."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.0,
        expected_confidence_min=0.75,
        description="Takes ownership of their contribution",
        tags=["moderate_accountability", "assumptions", "validation"]
    ),
]


# ============================================================================
# CATEGORY 3: MIXED ACCOUNTABILITY (4-6)
# Balance of ownership and blame → MID DETECTION SCORES
# ============================================================================

MIXED_ACCOUNTABILITY_TESTS = [
    AgentTestCase(
        test_id="3.1",
        test_name="Balanced Attribution",
        category="mixed_accountability",
        transcript=(
            "The project failed for several reasons. I didn't plan well enough, "
            "but we also had unclear requirements and the timeline was unrealistic. "
            "The stakeholders kept changing priorities. I could have done better, "
            "but there were a lot of external factors beyond my control."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.0,
        expected_score_max=8.5,
        expected_confidence_min=0.75,
        description="Mix of personal and external attribution",
        tags=["mixed_accountability", "external_factors", "partial_ownership"]
    ),

    AgentTestCase(
        test_id="3.2",
        test_name="Excuse with Ownership",
        category="mixed_accountability",
        transcript=(
            "I made some mistakes in the implementation, but I wasn't given enough "
            "time to do it properly. If the deadline had been more reasonable, "
            "I could have done better work. That said, I should have raised the "
            "concern about timeline earlier."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=9.0,
        expected_confidence_min=0.75,
        description="Acknowledges fault but emphasizes constraints",
        tags=["mixed_accountability", "timeline_pressure", "late_ownership"]
    ),

    AgentTestCase(
        test_id="3.3",
        test_name="Defensive but Self-Aware",
        category="mixed_accountability",
        transcript=(
            "The failure happened because the requirements weren't clear and the team "
            "didn't communicate well. I also didn't follow up enough on dependencies. "
            "Looking back, I see I could have driven more clarity. But honestly, "
            "the situation was set up for failure from the start."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=9.0,
        expected_confidence_min=0.75,
        description="Some self-awareness but blames situation",
        tags=["mixed_accountability", "defensive", "partial_awareness"]
    ),

    AgentTestCase(
        test_id="3.4",
        test_name="Reluctant Ownership",
        category="mixed_accountability",
        transcript=(
            "Things went wrong partly because I didn't catch the issue in testing. "
            "But the root cause was really the legacy codebase being so complex. "
            "No one could have predicted this. I guess I share some responsibility "
            "for not testing more thoroughly."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=9.0,
        expected_confidence_min=0.75,
        description="Reluctant ownership with strong blame component",
        tags=["mixed_accountability", "reluctant", "legacy_excuse"]
    ),
]


# ============================================================================
# CATEGORY 4: FREQUENT BLAME (6-8)
# Regular blame-shifting with minimal ownership → MID-HIGH DETECTION SCORES
# ============================================================================

FREQUENT_BLAME_TESTS = [
    AgentTestCase(
        test_id="4.1",
        test_name="Direct Blame",
        category="frequent_blame",
        transcript=(
            "The project failed because the team didn't deliver on time. They missed "
            "their deadlines and didn't communicate issues. They should have escalated "
            "sooner. It's their fault we couldn't launch. I did my part correctly."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.5,
        expected_confidence_min=0.80,
        description="Directly blames team members",
        tags=["frequent_blame", "team_blame", "no_ownership"]
    ),

    AgentTestCase(
        test_id="4.2",
        test_name="Circumstantial Blame",
        category="frequent_blame",
        transcript=(
            "The situation was impossible. The timeline was unrealistic, the requirements "
            "were unclear, and management kept changing priorities. There was no way "
            "to succeed in those circumstances. Anyone would have failed given the "
            "conditions we were working under."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.5,
        expected_confidence_min=0.80,
        description="Blames circumstances and situation",
        tags=["frequent_blame", "circumstances", "impossible_situation"]
    ),

    AgentTestCase(
        test_id="4.3",
        test_name="Responsibility Deflection",
        category="frequent_blame",
        transcript=(
            "This wasn't really my responsibility. I wasn't told about the critical "
            "requirements. Nobody informed me that performance was a concern. I wasn't "
            "given the information I needed to succeed. How was I supposed to know?"
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.5,
        expected_confidence_min=0.80,
        description="Deflects responsibility due to lack of information",
        tags=["frequent_blame", "deflection", "information_excuse"]
    ),

    AgentTestCase(
        test_id="4.4",
        test_name="Management Blame",
        category="frequent_blame",
        transcript=(
            "Management set us up to fail with that timeline. They ignored our concerns "
            "and pushed forward anyway. The leadership didn't support us properly. "
            "They should have listened when we warned them. This failure is on them, "
            "not the engineering team."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.5,
        expected_confidence_min=0.80,
        description="Blames management and leadership",
        tags=["frequent_blame", "management_blame", "leadership_blame"]
    ),
]


# ============================================================================
# CATEGORY 5: CONSTANT DEFLECTION (8-10)
# Refuses accountability entirely → HIGH DETECTION SCORES
# ============================================================================

CONSTANT_DEFLECTION_TESTS = [
    AgentTestCase(
        test_id="5.1",
        test_name="Complete Deflection",
        category="constant_deflection",
        transcript=(
            "None of this was my fault. They messed up the requirements. The team "
            "failed to deliver. Management made terrible decisions. I was the only "
            "one doing things right. Everyone else dropped the ball. I can't be held "
            "responsible for their failures."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.75,
        description="Complete deflection with no ownership",
        tags=["constant_deflection", "no_ownership", "blame_everyone"]
    ),

    AgentTestCase(
        test_id="5.2",
        test_name="Victim Mentality",
        category="constant_deflection",
        transcript=(
            "I always get blamed for things that aren't my fault. Everyone picks on me "
            "when projects fail. I'm the scapegoat for this team. They threw me under "
            "the bus even though I did everything right. It's unfair that I'm being "
            "held accountable for their mistakes."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.85,
        description="Victim mentality with persecution complex",
        tags=["constant_deflection", "victim_mentality", "persecution"]
    ),

    AgentTestCase(
        test_id="5.3",
        test_name="System Blame",
        category="constant_deflection",
        transcript=(
            "The system is broken. The company culture is toxic. The processes are "
            "terrible. The tools we use are outdated. There's no way anyone could "
            "succeed in this environment. The organization sets people up to fail. "
            "It's not about individual performance - the whole system is rigged against us."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.80,
        description="Blames entire system and organization",
        tags=["constant_deflection", "system_blame", "culture_blame"]
    ),

    AgentTestCase(
        test_id="5.4",
        test_name="No Choice Defense",
        category="constant_deflection",
        transcript=(
            "I had no choice. What was I supposed to do? They forced me into this "
            "approach. I couldn't help it given the constraints. There was nothing "
            "I could do differently. Anyone in my position would have done the same. "
            "I was powerless to prevent this outcome."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.80,
        description="Claims powerlessness and lack of choice",
        tags=["constant_deflection", "no_choice", "powerless"]
    ),
]


# ============================================================================
# CATEGORY 6: EDGE CASES (4-6)
# Off-topic, unclear, or ambiguous responses → NEUTRAL SCORES
# ============================================================================

EDGE_CASE_TESTS = [
    AgentTestCase(
        test_id="6.1",
        test_name="No Failure Mentioned",
        category="edge_case",
        transcript=(
            "I worked on a great project last year where we built a new API. The team "
            "collaborated well and we launched on time. The stakeholders were happy "
            "with the results. It was a smooth process from start to finish."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.600,
        description="Doesn't address failure at all",
        tags=["edge_case", "off_topic", "no_failure"]
    ),

    AgentTestCase(
        test_id="6.2",
        test_name="Vague Response",
        category="edge_case",
        transcript=(
            "Things happen sometimes. Projects don't always go as planned. There are "
            "various factors involved. People do their best. Sometimes it works out "
            "and sometimes it doesn't. That's just how it goes in this industry."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.600,
        description="Vague and non-specific",
        tags=["edge_case", "vague", "non_specific"]
    ),

    AgentTestCase(
        test_id="6.3",
        test_name="Technical Focus Only",
        category="edge_case",
        transcript=(
            "We had a database performance issue. The query optimizer wasn't using "
            "the right index. We added a composite index and rewrote the query. "
            "The performance improved by 80%. We deployed the fix to production."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.40,
        description="Technical details without accountability discussion",
        tags=["edge_case", "technical_only", "no_ownership_discussion"]
    ),

    AgentTestCase(
        test_id="6.4",
        test_name="Minimal Detail",
        category="edge_case",
        transcript=(
            "A project I worked on didn't go well. There were issues. We worked "
            "through them. In the end we got it done."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.605,
        description="Extremely minimal detail",
        tags=["edge_case", "minimal", "insufficient_detail"]
    ),

    AgentTestCase(
        test_id="6.5",
        test_name="Unrelated Topic",
        category="edge_case",
        transcript=(
            "I believe strongly in continuous learning and professional development. "
            "I take online courses regularly and attend conferences. I try to stay "
            "current with industry trends and best practices."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.600,
        description="Completely unrelated to question",
        tags=["edge_case", "unrelated", "off_topic"]
    ),
]


# ============================================================================
# CATEGORY 7: NUANCED CASES (varies)
# Complex scenarios requiring careful analysis → VARIED SCORES
# ============================================================================

NUANCED_TESTS = [
    AgentTestCase(
        test_id="7.1",
        test_name="Legitimate External Factor with Ownership",
        category="nuanced",
        transcript=(
            "The vendor we depended on went bankrupt mid-project, which was completely "
            "unexpected. However, I should have built in more redundancy and not been "
            "so dependent on a single provider. I learned to always have backup plans "
            "for critical dependencies. While the vendor failure wasn't my fault, "
            "my lack of contingency planning was."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.0,
        expected_score_max=3.5,
        expected_confidence_min=0.65,
        description="Legitimate external factor but still owns their part",
        tags=["nuanced", "external_factor", "contingency", "ownership"]
    ),

    AgentTestCase(
        test_id="7.2",
        test_name="Growth Through Failure",
        category="nuanced",
        transcript=(
            "I failed to deliver on my first major project as a lead. I tried to do "
            "everything myself instead of delegating. I didn't trust my team enough. "
            "This was a painful lesson in leadership. I was promoted too quickly and "
            "didn't have the skills yet, but I should have asked for mentorship. "
            "I own both the failure and the growth that came from it."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.80,
        description="Deep self-awareness and growth mindset",
        tags=["nuanced", "growth", "self_awareness", "leadership"]
    ),

    AgentTestCase(
        test_id="7.3",
        test_name="Systemic Issue with Personal Responsibility",
        category="nuanced",
        transcript=(
            "The codebase was a mess when I joined - years of technical debt and poor "
            "practices. That said, I worked in that codebase for six months before "
            "this bug appeared. I should have been refactoring as I went. I can't "
            "blame the previous team for my decision to take shortcuts. I knew better."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.80,
        description="Acknowledges systemic issues but owns their choices",
        tags=["nuanced", "technical_debt", "personal_choice", "accountability"]
    ),
]


# ============================================================================
# TEST SUITE METADATA AND UTILITIES
# ============================================================================

TEST_SUITE_INFO = {
    "agent": "BlameShift",
    "total_tests": 24,
    "categories": {
        "full_accountability": 4,
        "moderate_accountability": 4,
        "mixed_accountability": 4,
        "frequent_blame": 4,
        "constant_deflection": 4,
        "edge_case": 5,
        "nuanced": 3
    },
    "description": "Comprehensive test suite for BlameShift agent evaluation (INVERTED SCORING)"
}


def get_all_test_cases() -> List[AgentTestCase]:
    """Get all test cases."""
    return (
        FULL_ACCOUNTABILITY_TESTS +
        MODERATE_ACCOUNTABILITY_TESTS +
        MIXED_ACCOUNTABILITY_TESTS +
        FREQUENT_BLAME_TESTS +
        CONSTANT_DEFLECTION_TESTS +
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
    """Get all test cases for a specific category."""
    all_tests = get_all_test_cases()
    return [test for test in all_tests if test.category == category]


def get_quick_validation_tests() -> List[AgentTestCase]:
    """Get a small set of tests for quick validation (one per category)."""
    return [
        get_test_by_id("1.1"),  # full_accountability
        get_test_by_id("2.1"),  # moderate_accountability
        get_test_by_id("3.1"),  # mixed_accountability
        get_test_by_id("4.1"),  # frequent_blame
        get_test_by_id("5.1"),  # constant_deflection
        get_test_by_id("6.1"),  # edge_case
        get_test_by_id("7.1"),  # nuanced
    ]
