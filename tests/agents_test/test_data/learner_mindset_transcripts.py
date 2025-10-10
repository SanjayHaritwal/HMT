"""
Test data for LearnerMindset agent.

This module contains comprehensive test cases for evaluating the LearnerMindset
agent's ability to detect growth mindset, learning eagerness, and continuous
improvement orientation.

LearnerMindset Agent Architecture:
- Hybrid: LLM (65%) + Rule-based (35%)
- Pattern Detection:
  - GROWTH_PATTERNS: 5 categories (learning_eagerness, learning_actions,
    curiosity_indicators, skill_development, future_learning)
  - FIXED_PATTERNS: 3 categories (resistance_to_learning, know_it_all,
    fixed_ability_beliefs)
  - OUTCOME_PATTERNS: 2 categories (skill_acquisition, knowledge_application)
- Aggressive scoring logic: Returns extremes (7-10 or 1-3) when patterns match
- Skill extraction for concrete evidence

Scoring Rubric:
- 8-10: Strong growth mindset with concrete learning examples
- 6-7:  Demonstrates learning orientation with some examples
- 4-5:  Mixed - mentions learning but lacks depth
- 2-3:  Limited learning focus, task-focused
- 0-1:  Fixed mindset, resistance to learning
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
STANDARD_QUESTION = "How do you approach learning new skills or technologies in your work?"


# ============================================================================
# CATEGORY 1: STRONG GROWTH MINDSET (8-10)
# ============================================================================

STRONG_GROWTH_CASES = [
    AgentTestCase(
        test_id="1.1",
        test_name="Concrete Learning Actions",
        category="strong_growth",
        transcript=(
            "I enrolled in three courses this year - React, AWS, and machine learning. "
            "I love learning new technologies and actively seek opportunities to grow. "
            "I'm currently studying Docker and plan to master Kubernetes next quarter. "
            "Learning keeps me excited about my work."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=6.5,
        expected_confidence_min=0.20,
        description="Multiple courses, specific skills, future plans",
        tags=["strong_growth", "learning_actions", "specific_skills"]
    ),

    AgentTestCase(
        test_id="1.2",
        test_name="Eager Continuous Learner",
        category="strong_growth",
        transcript=(
            "I'm passionate about continuous learning. I read technical blogs daily, "
            "attend workshops monthly, and completed two certifications last year. "
            "I actively seek feedback to improve and always ask questions to understand "
            "things deeply. Learning is a core part of who I am."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.0,
        expected_confidence_min=0.30,
        description="Passion for learning, multiple actions, continuous improvement",
        tags=["strong_growth", "eagerness", "continuous"]
    ),

    AgentTestCase(
        test_id="1.3",
        test_name="Curiosity Driven Growth",
        category="strong_growth",
        transcript=(
            "I'm naturally curious and wanted to understand how microservices work, "
            "so I did a deep dive into the topic. I experimented with different "
            "architectures, asked lots of questions, and built a prototype. I learned "
            "Python to implement it and now I'm exploring Rust for performance."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=6.5,
        expected_confidence_min=0.20,
        description="Curiosity, experimentation, skill acquisition",
        tags=["strong_growth", "curiosity", "hands_on"]
    ),

    AgentTestCase(
        test_id="1.4",
        test_name="Self-Directed Learning",
        category="strong_growth",
        transcript=(
            "I'm self-taught in many areas. I developed my skills through online courses, "
            "practice projects, and seeking mentorship. I recently upskilled in cloud "
            "technologies and gained proficiency in data structures. I'm excited about "
            "my learning path and eager to master more."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=6.5,
        expected_confidence_min=0.15,
        description="Self-directed, skill development, eagerness",
        tags=["strong_growth", "self_taught", "upskilling"]
    ),
]


# ============================================================================
# CATEGORY 2: MODERATE GROWTH MINDSET (6-7)
# ============================================================================

MODERATE_GROWTH_CASES = [
    AgentTestCase(
        test_id="2.1",
        test_name="Some Learning Mentioned",
        category="moderate_growth",
        transcript=(
            "I try to learn new things when I have time. I took a course on React "
            "last year and it helped. I'm open to learning more when opportunities "
            "come up. I think continuous improvement is important."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=7.0,
        expected_confidence_min=0.50,
        description="Passive learning, one example, general statements",
        tags=["moderate_growth", "passive", "limited_examples"]
    ),

    AgentTestCase(
        test_id="2.2",
        test_name="Learning When Needed",
        category="moderate_growth",
        transcript=(
            "When I need to learn something for a project, I research it and figure "
            "it out. I learned some new tools recently for work. I'm willing to "
            "pick up new skills when necessary."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.0,
        expected_confidence_min=0.30,
        description="Reactive learning, work-driven",
        tags=["moderate_growth", "reactive", "necessity_driven"]
    ),

    AgentTestCase(
        test_id="2.3",
        test_name="General Growth Mindset",
        category="moderate_growth",
        transcript=(
            "I believe in personal growth and development. I think learning is "
            "valuable and I try to improve my skills. I'm interested in new "
            "technologies and want to stay current."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.30,
        description="Generic statements, no concrete examples",
        tags=["moderate_growth", "generic", "no_specifics"]
    ),

    AgentTestCase(
        test_id="2.4",
        test_name="Occasional Learning",
        category="moderate_growth",
        transcript=(
            "I attended a workshop last year on cloud computing. It was useful. "
            "I might take another course sometime. I'm generally open to learning "
            "new things when they're relevant to my role."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=4.0,
        expected_confidence_min=0.50,
        description="Occasional action, conditional interest",
        tags=["moderate_growth", "occasional", "conditional"]
    ),
]


# ============================================================================
# CATEGORY 3: WEAK GROWTH MINDSET (4-5)
# ============================================================================

WEAK_GROWTH_CASES = [
    AgentTestCase(
        test_id="3.1",
        test_name="Task Focus Over Learning",
        category="weak_growth",
        transcript=(
            "I focus on getting tasks done efficiently. I use what I already know "
            "to deliver projects. Learning is fine but I prioritize execution. "
            "I'm comfortable with my current skill set."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=5.0,
        expected_confidence_min=0.10,
        description="Task-focused, comfortable with current skills",
        tags=["weak_growth", "task_focused", "comfortable"]
    ),

    AgentTestCase(
        test_id="3.2",
        test_name="Minimal Learning Interest",
        category="weak_growth",
        transcript=(
            "I learn when absolutely required for my job. I prefer to stick with "
            "technologies I'm familiar with. I've been doing this for years and "
            "know what works. Learning takes time away from actual work."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.30,
        description="Resistance indicators, prefers familiar, sees learning as burden",
        tags=["weak_growth", "resistance", "familiar_preference"]
    ),

    AgentTestCase(
        test_id="3.3",
        test_name="Superficial Learning Claims",
        category="weak_growth",
        transcript=(
            "I think learning is important. Everyone should learn. I stay updated "
            "on trends by reading headlines. I'm aware of new technologies even "
            "though I haven't used them."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.0,
        expected_confidence_min=0.50,
        description="Surface-level claims, no action or depth",
        tags=["weak_growth", "superficial", "no_action"]
    ),

    AgentTestCase(
        test_id="3.4",
        test_name="Passive About Growth",
        category="weak_growth",
        transcript=(
            "If my company offers training, I'll attend. I don't really seek out "
            "learning on my own. I'm fine with where I am skill-wise. I do what's "
            "required but don't go beyond that."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.25,
        description="Passive attitude, no initiative",
        tags=["weak_growth", "passive", "no_initiative"]
    ),
]


# ============================================================================
# CATEGORY 4: FIXED MINDSET / RESISTANCE (1-3)
# ============================================================================

FIXED_MINDSET_CASES = [
    AgentTestCase(
        test_id="4.1",
        test_name="Explicit Resistance",
        category="fixed_mindset",
        transcript=(
            "I already know everything I need for my job. Learning new things is "
            "a waste of time at this point. I'm too experienced to sit through "
            "training sessions. There's nothing new to learn in my field."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=0.5,
        expected_score_max=1.5,
        expected_confidence_min=0.50,
        description="Multiple resistance patterns, know-it-all attitude",
        tags=["fixed_mindset", "resistance", "know_it_all"]
    ),

    AgentTestCase(
        test_id="4.2",
        test_name="Fixed Ability Beliefs",
        category="fixed_mindset",
        transcript=(
            "I'm not good at learning new technical things. Some people are naturally "
            "talented with technology and others aren't. I've tried to learn programming "
            "but I just can't do it. You either have it or you don't."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=4.8,
        expected_confidence_min=0.50,
        description="Fixed ability beliefs, natural talent mindset",
        tags=["fixed_mindset", "fixed_ability", "natural_talent"]
    ),

    AgentTestCase(
        test_id="4.3",
        test_name="Learning Unnecessary",
        category="fixed_mindset",
        transcript=(
            "I don't need to learn new things. I'm already an expert in my domain. "
            "Training is pointless for someone at my level. I have nothing to gain "
            "from additional education or courses."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.0,
        expected_confidence_min=0.20,
        description="Expert claims, no need for learning",
        tags=["fixed_mindset", "expert_claims", "no_need"]
    ),

    AgentTestCase(
        test_id="4.4",
        test_name="Age-Based Resistance",
        category="fixed_mindset",
        transcript=(
            "I'm too old to learn new technologies now. That's for younger people. "
            "I'm beyond the age where learning makes sense. I've been doing this "
            "long enough that I don't need to change my approach."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=5.0,
        expected_confidence_min=0.15,
        description="Age-based resistance, set in ways",
        tags=["fixed_mindset", "age_resistance", "set_ways"]
    ),
]


# ============================================================================
# CATEGORY 5: EDGE CASES
# ============================================================================

EDGE_CASES = [
    AgentTestCase(
        test_id="5.1",
        test_name="Minimal Response",
        category="edge_case",
        transcript="I complete my work assignments and follow project requirements as needed.",
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=5.5,
        expected_confidence_min=0.30,
        description="No learning discussion, neutral task focus",
        tags=["edge_case", "minimal", "neutral"]
    ),

    AgentTestCase(
        test_id="5.2",
        test_name="Off-Topic",
        category="edge_case",
        transcript=(
            "I think the industry is changing rapidly. Companies need to adapt. "
            "Technology is evolving. The market is competitive. Innovation matters."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.25,
        description="Generic industry talk, no personal learning",
        tags=["edge_case", "off_topic", "generic"]
    ),

    AgentTestCase(
        test_id="5.3",
        test_name="Mixed Signals",
        category="edge_case",
        transcript=(
            "I love learning but I'm too busy. I want to take courses but haven't "
            "found time. I think growth is important but I'm comfortable where I am. "
            "I'm curious but also satisfied with my current knowledge."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.5,
        expected_confidence_min=0.25,
        description="Contradictory signals between interest and action",
        tags=["edge_case", "mixed", "contradictory"]
    ),

    AgentTestCase(
        test_id="5.4",
        test_name="Past Learning Only",
        category="edge_case",
        transcript=(
            "I learned a lot in college and in my first few jobs. I acquired many "
            "skills back then. I was eager to learn when I started my career. "
            "Those early years shaped my expertise."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.0,
        expected_confidence_min=0.25,
        description="Past tense only, no current/future learning",
        tags=["edge_case", "past_only", "no_current"]
    ),

    AgentTestCase(
        test_id="5.5",
        test_name="Learning Keywords Only",
        category="edge_case",
        transcript=(
            "Learning. Growth. Development. Skills. Knowledge. Training. Education. "
            "Improvement. Mastery. Expertise. Courses. Study."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=7.0,
        expected_confidence_min=0.30,
        description="Keywords without context or examples",
        tags=["edge_case", "keywords", "no_context"]
    ),
]


# ============================================================================
# CATEGORY 6: NUANCED CASES
# ============================================================================

NUANCED_CASES = [
    AgentTestCase(
        test_id="6.1",
        test_name="Balanced Learner",
        category="nuanced",
        transcript=(
            "I balance learning with execution. I took a course on system design "
            "last quarter which I applied to our current project. I'm selective "
            "about what I learn - it needs to add value. Next, I plan to study "
            "advanced algorithms to improve our search performance."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=6.5,
        expected_confidence_min=0.50,
        description="Strategic learning with application",
        tags=["nuanced", "strategic", "applied"]
    ),

    AgentTestCase(
        test_id="6.2",
        test_name="Experienced Learner",
        category="nuanced",
        transcript=(
            "After 15 years in the field, I've learned what learning approaches work "
            "best for me. I focus on depth over breadth now. I recently did a deep "
            "dive into distributed systems through a combination of books, courses, "
            "and hands-on projects. Experience hasn't made me stop learning; it's made "
            "me more intentional about it."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.0,
        expected_score_max=6.0,
        expected_confidence_min=0.50,
        description="Mature learning approach, intentional growth",
        tags=["nuanced", "experienced", "intentional"]
    ),

    AgentTestCase(
        test_id="6.3",
        test_name="Learning Through Teaching",
        category="nuanced",
        transcript=(
            "I learn by teaching others. When I mentor junior developers, I often "
            "discover gaps in my own knowledge and fill them. I also learn new "
            "perspectives from questions they ask. I took on teaching a workshop "
            "on APIs which forced me to master the topic thoroughly."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=2.5,
        expected_confidence_min=0.30,
        description="Learn through teaching, metacognitive awareness",
        tags=["nuanced", "teaching", "mentorship"]
    ),
]


# ============================================================================
# COMBINED TEST SUITE
# ============================================================================

ALL_TEST_CASES: List[AgentTestCase] = (
    STRONG_GROWTH_CASES +
    MODERATE_GROWTH_CASES +
    WEAK_GROWTH_CASES +
    FIXED_MINDSET_CASES +
    EDGE_CASES +
    NUANCED_CASES
)


def get_all_test_cases() -> List[AgentTestCase]:
    """Get all test cases for LearnerMindset agent."""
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
    "agent": "LearnerMindset",
    "total_tests": len(ALL_TEST_CASES),
    "categories": {
        "strong_growth": len(STRONG_GROWTH_CASES),
        "moderate_growth": len(MODERATE_GROWTH_CASES),
        "weak_growth": len(WEAK_GROWTH_CASES),
        "fixed_mindset": len(FIXED_MINDSET_CASES),
        "edge_case": len(EDGE_CASES),
        "nuanced": len(NUANCED_CASES),
    },
    "description": "Comprehensive test suite for LearnerMindset agent evaluation"
}
