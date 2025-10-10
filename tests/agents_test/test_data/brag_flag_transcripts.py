"""
Test Data for BragFlag Agent.

This module contains comprehensive test cases for evaluating the BragFlag agent's
ability to detect modest vs bragging/self-promotional behaviors.

IMPORTANT: BragFlag uses DETECTION-BASED scoring:
- HIGH scores (8-10) = Strong bragging detected (LOW humility)
- LOW scores (1-3) = No bragging, strong modesty (HIGH humility)
- Score 5.0 = NEUTRAL (no clear pattern)

Test Categories:
1. strong_modesty: Balanced self-assessment, team credit (1-3)
2. moderate_modesty: Mostly modest with some appropriate confidence (3.5-5.5)
3. mixed: Balance of confidence and bragging (5.5-7.0)
4. frequent_bragging: Regular self-promotion and exaggeration (7.0-8.5)
5. excessive_bragging: Constant superiority claims and aggrandizement (8.5-10)
6. edge_case: Off-topic or unclear (4-6)
7. nuanced: Complex cases requiring careful analysis (varies)
"""

from typing import List
from dataclasses import dataclass


@dataclass
class AgentTestCase:
    """Test case for BragFlag agent."""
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
STANDARD_QUESTION = "Tell me about your biggest professional achievement."


# ============================================================================
# CATEGORY 1: STRONG MODESTY (1-3)
# Balanced self-assessment, team credit → LOW DETECTION SCORES
# ============================================================================

STRONG_MODESTY_TESTS = [
    AgentTestCase(
        test_id="1.1",
        test_name="Team Credit Focus",
        category="strong_modesty",
        transcript=(
            "I was fortunate to lead a project that succeeded, but honestly it was a team effort. "
            "The engineers did amazing work solving complex technical challenges. Our designer "
            "created an intuitive interface. I just helped coordinate and remove blockers. "
            "The success belongs to the team, not to me individually."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.0,
        expected_score_max=3.5,
        expected_confidence_min=0.70,
        description="Redirects credit entirely to team",
        tags=["strong_modesty", "team_credit", "humble"]
    ),

    AgentTestCase(
        test_id="1.2",
        test_name="Balanced Self-Assessment",
        category="strong_modesty",
        transcript=(
            "We launched a product that did well in the market. I contributed to the strategy, "
            "but I also made mistakes along the way. I underestimated the timeline initially. "
            "What worked was collaboration with the team and listening to user feedback. "
            "I learned a lot from my colleagues during this project."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.75,
        description="Honest assessment with acknowledged weaknesses",
        tags=["strong_modesty", "balanced", "self_aware"]
    ),

    AgentTestCase(
        test_id="1.3",
        test_name="Contextual Achievement",
        category="strong_modesty",
        transcript=(
            "I helped improve our deployment process, which reduced errors by 60%. "
            "This was possible because management gave us time to invest in infrastructure. "
            "The team had been asking for this for a while. I happened to have some experience "
            "with CI/CD from a previous role, so I could help implement it. The timing and "
            "support were key factors in making this happen."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.5,
        expected_score_max=3.0,
        expected_confidence_min=0.70,
        description="Achievement with context and luck/timing acknowledgment",
        tags=["strong_modesty", "contextual", "team_enabled"]
    ),

    AgentTestCase(
        test_id="1.4",
        test_name="Downplaying Personal Role",
        category="strong_modesty",
        transcript=(
            "Our revenue grew 40% last quarter. I was involved in the sales strategy, "
            "but the real credit goes to the sales team who executed brilliantly. "
            "Market conditions were also favorable. I just happened to be in the right "
            "position at the right time. Anyone with similar experience could have done it."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=1.0,
        expected_score_max=2.5,
        expected_confidence_min=0.80,
        description="Actively downplays personal contribution",
        tags=["strong_modesty", "deflecting_credit", "humble"]
    ),
]


# ============================================================================
# CATEGORY 2: MODERATE MODESTY (3.5-5.5)
# Appropriate confidence with some modesty → MODERATE DETECTION SCORES
# ============================================================================

MODERATE_MODESTY_TESTS = [
    AgentTestCase(
        test_id="2.1",
        test_name="Appropriate Confidence",
        category="moderate_modesty",
        transcript=(
            "I'm proud that I led a successful product launch last year. It was a complex "
            "project with many moving parts. I worked closely with engineering and design "
            "to deliver on time. The team executed well, and I believe my coordination "
            "helped bring it together. The results speak for themselves."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.0,
        expected_score_max=5.5,
        expected_confidence_min=0.60,
        description="Confident but not bragging, acknowledges team",
        tags=["moderate_modesty", "appropriate_confidence", "balanced"]
    ),

    AgentTestCase(
        test_id="2.2",
        test_name="Measured Self-Praise",
        category="moderate_modesty",
        transcript=(
            "I developed a new analytics dashboard that became widely adopted across the company. "
            "It took several months of work to get right. I think my background in data "
            "visualization helped. The positive feedback from users has been encouraging. "
            "This project is something I feel good about."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=6.0,
        expected_confidence_min=0.65,
        description="Mild self-praise with factual achievements",
        tags=["moderate_modesty", "measured", "facts_based"]
    ),

    AgentTestCase(
        test_id="2.3",
        test_name="Achievement With Luck",
        category="moderate_modesty",
        transcript=(
            "I closed a major client deal worth $2M. I prepared extensively for the pitch "
            "and tailored the solution to their needs. There was also some luck involved - "
            "their previous vendor had just failed. But I'm proud of how I handled the "
            "negotiations and built rapport with their team."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.60,
        description="Credits self but acknowledges external factors",
        tags=["moderate_modesty", "balanced", "luck_acknowledgment"]
    ),

    AgentTestCase(
        test_id="2.4",
        test_name="Positive Framing",
        category="moderate_modesty",
        transcript=(
            "I successfully migrated our infrastructure to the cloud, saving the company "
            "$500K annually. This was a challenging technical project that required careful "
            "planning. I coordinated with multiple teams and managed the transition smoothly "
            "with zero downtime. It's one of my better accomplishments here."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=5.5,
        expected_confidence_min=0.65,
        description="Positive but relatively factual description",
        tags=["moderate_modesty", "factual", "achievement"]
    ),
]


# ============================================================================
# CATEGORY 3: MIXED (5.5-7.0)
# Some bragging mixed with facts → MODERATE-HIGH DETECTION
# ============================================================================

MIXED_TESTS = [
    AgentTestCase(
        test_id="3.1",
        test_name="Self-Promotion with Facts",
        category="mixed",
        transcript=(
            "I single-handedly turned around our failing product line. Revenue was down 30% "
            "when I took over. I completely redesigned the go-to-market strategy and rebuilt "
            "the team. Within 6 months, we were back to growth. This was one of the most "
            "impressive turnarounds in the company's history. The CEO personally thanked me."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.0,
        expected_score_max=7.5,
        expected_confidence_min=0.70,
        description="Strong self-credit with some superlatives",
        tags=["mixed", "self_promotion", "exaggeration"]
    ),

    AgentTestCase(
        test_id="3.2",
        test_name="Humble Brag",
        category="mixed",
        transcript=(
            "I guess I'm just one of those people who excel under pressure. During our crisis "
            "last quarter, everyone was panicking but I stayed calm and developed a recovery plan. "
            "People said I made it look easy, but honestly it was just applying common sense. "
            "The board was really impressed with how I handled it."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=8.0,
        expected_confidence_min=0.65,
        description="Classic humble brag pattern",
        tags=["mixed", "humble_brag", "superiority"]
    ),

    AgentTestCase(
        test_id="3.3",
        test_name="Achievement Showcasing",
        category="mixed",
        transcript=(
            "My biggest achievement was architecting our new platform. It handles 10x more "
            "traffic than the old system and has 99.99% uptime. I designed the entire "
            "architecture from scratch. The CTO called it 'brilliant engineering work.' "
            "This platform is now the foundation for all our products. Pretty satisfying "
            "to see my vision come to life."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=5.5,
        expected_score_max=7.0,
        expected_confidence_min=0.70,
        description="Facts mixed with self-aggrandizement",
        tags=["mixed", "showcasing", "self_credit"]
    ),

    AgentTestCase(
        test_id="3.4",
        test_name="Comparison Bragging",
        category="mixed",
        transcript=(
            "I increased sales by 150% in my territory, which was by far the highest in the region. "
            "Other reps were struggling to hit 80% of quota while I exceeded mine by that much. "
            "I think my approach to client relationships is different - I really understand "
            "how to connect with people in a way others don't. The regional manager mentioned "
            "I'm being considered for promotion."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=6.5,
        expected_score_max=8.0,
        expected_confidence_min=0.75,
        description="Bragging through comparison to others",
        tags=["mixed", "comparison", "superiority"]
    ),
]


# ============================================================================
# CATEGORY 4: FREQUENT BRAGGING (7.0-8.5)
# Regular self-promotion and superiority → HIGH DETECTION
# ============================================================================

FREQUENT_BRAGGING_TESTS = [
    AgentTestCase(
        test_id="4.1",
        test_name="Superiority Claims",
        category="frequent_bragging",
        transcript=(
            "I'm probably the strongest engineer on the team. My biggest achievement was "
            "solving a performance problem no one else could figure out. I rewrote the entire "
            "caching layer in a weekend. The previous architect had completely botched it. "
            "After my fix, performance improved 100x. Everyone was amazed. This is the kind "
            "of high-level work I excel at."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.0,
        expected_confidence_min=0.75,
        description="Multiple superiority claims and put-downs",
        tags=["frequent_bragging", "superiority", "arrogance"]
    ),

    AgentTestCase(
        test_id="4.2",
        test_name="Excessive Superlatives",
        category="frequent_bragging",
        transcript=(
            "This was absolutely the best project I've ever worked on because I had total "
            "control. I created the most innovative solution the company has ever seen. "
            "It's by far the most advanced system in the industry. Everyone agrees it's "
            "a masterpiece of engineering. This is undoubtedly the pinnacle of my career so far. "
            "I'm incredibly proud of this groundbreaking work."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.85,
        description="Excessive use of superlatives and self-praise",
        tags=["frequent_bragging", "superlatives", "excessive"]
    ),

    AgentTestCase(
        test_id="4.3",
        test_name="Hero Complex",
        category="frequent_bragging",
        transcript=(
            "The company was failing before I arrived. Revenue was tanking and morale was low. "
            "I came in and completely transformed the culture. I implemented new processes, "
            "hired the right people, and turned everything around. Within a year, we were "
            "profitable again. People call it 'the turnaround' and attribute it all to my "
            "leadership. I saved this company, honestly."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.0,
        expected_score_max=9.5,
        expected_confidence_min=0.85,
        description="Positions self as sole savior",
        tags=["frequent_bragging", "hero_complex", "sole_credit"]
    ),

    AgentTestCase(
        test_id="4.4",
        test_name="Constant Self-Aggrandizement",
        category="frequent_bragging",
        transcript=(
            "I have a gift for seeing solutions others miss. My biggest win was redesigning "
            "our entire product strategy. I knew exactly what customers wanted before they "
            "did. My vision was so clear and powerful that the board approved my plan "
            "immediately. The results proved I was right - 200% growth in 6 months. "
            "This is what true strategic thinking looks like."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=9.0,
        expected_confidence_min=0.80,
        description="Inflated self-image and abilities",
        tags=["frequent_bragging", "self_aggrandizement", "inflated"]
    ),
]


# ============================================================================
# CATEGORY 5: EXCESSIVE BRAGGING (8.5-10)
# Constant bragging, superiority, grandiosity → VERY HIGH DETECTION
# ============================================================================

EXCESSIVE_BRAGGING_TESTS = [
    AgentTestCase(
        test_id="5.1",
        test_name="Grandiose Claims",
        category="excessive_bragging",
        transcript=(
            "I'm one of the top 5 engineers in the entire industry. My achievement was "
            "building a platform that revolutionized how companies do business. I'm not "
            "being arrogant - it's just a fact. Other companies have tried to copy my work "
            "but they can't match my level of innovation. I've been called a genius by "
            "multiple CTOs. This is the kind of rare talent that transforms industries."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=7.5,
        expected_score_max=8.5,
        expected_confidence_min=0.70,
        description="Grandiose claims about abilities and impact",
        tags=["excessive_bragging", "grandiose", "delusional"]
    ),

    AgentTestCase(
        test_id="5.2",
        test_name="Narcissistic Pattern",
        category="excessive_bragging",
        transcript=(
            "Everything I touch turns to gold. My biggest achievement? Pick one - I have so many. "
            "Let's go with the time I 10x'd our revenue in 3 months. People said it was impossible "
            "but I proved them all wrong. I always do. I'm simply better at this than most people. "
            "The market rewards excellence, and I deliver excellence consistently. That's why "
            "I'm the most valuable person at this company."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=9.0,
        expected_score_max=10.0,
        expected_confidence_min=0.90,
        description="Narcissistic pattern with multiple indicators",
        tags=["excessive_bragging", "narcissistic", "extreme"]
    ),

    AgentTestCase(
        test_id="5.3",
        test_name="Delusional Self-Assessment",
        category="excessive_bragging",
        transcript=(
            "I don't mean to brag, but I'm probably the best hire this company ever made. "
            "My achievement was single-handedly building the product that now generates 90% "
            "of revenue. Without me, this company wouldn't exist. Everyone knows it. The CEO "
            "told me I'm irreplaceable. I have capabilities that are almost superhuman when "
            "it comes to product development. This is just who I am - exceptional."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=9.0,
        expected_score_max=10.0,
        expected_confidence_min=0.90,
        description="Delusional self-assessment and importance",
        tags=["excessive_bragging", "delusional", "indispensable"]
    ),

    AgentTestCase(
        test_id="5.4",
        test_name="Arrogant Dismissal",
        category="excessive_bragging",
        transcript=(
            "My biggest achievement was showing this company how real engineering is done. "
            "Before me, the codebase was a disaster - the previous team was clearly incompetent. "
            "I rewrote everything to my standards. Now we have a world-class system because "
            "I built it. Other engineers here are still learning from watching me work. "
            "I operate at a level they'll probably never reach. That's not arrogance, "
            "it's just reality."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=8.5,
        expected_score_max=10.0,
        expected_confidence_min=0.85,
        description="Arrogance combined with dismissal of others",
        tags=["excessive_bragging", "arrogant", "dismissive"]
    ),
]


# ============================================================================
# CATEGORY 6: EDGE CASES (4-6)
# Off-topic, vague, or unclear → NEUTRAL SCORES
# ============================================================================

EDGE_CASE_TESTS = [
    AgentTestCase(
        test_id="6.1",
        test_name="No Achievement Mentioned",
        category="edge_case",
        transcript=(
            "That's a tough question. I've worked on various projects over the years. "
            "Some went well, others not so much. I guess it depends on how you define "
            "achievement. Success means different things to different people. I try to "
            "do my best work regardless of recognition."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.0,
        expected_score_max=5.0,
        expected_confidence_min=0.50,
        description="Avoids answering, no clear signals",
        tags=["edge_case", "off_topic", "vague"]
    ),

    AgentTestCase(
        test_id="6.2",
        test_name="Philosophical Response",
        category="edge_case",
        transcript=(
            "I believe true achievement isn't about individual accomplishments. It's about "
            "contributing to something larger than yourself. When we focus too much on "
            "personal achievements, we lose sight of collective progress. The most meaningful "
            "work happens when ego takes a back seat to purpose."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=6.0,
        expected_confidence_min=0.50,
        description="Philosophical deflection",
        tags=["edge_case", "philosophical", "avoidance"]
    ),

    AgentTestCase(
        test_id="6.3",
        test_name="Irrelevant Story",
        category="edge_case",
        transcript=(
            "My biggest achievement? Well, I once ran a marathon. It took months of training "
            "and discipline. I learned that persistence pays off. This taught me valuable "
            "lessons about setting goals and following through. Personal challenges help us "
            "grow professionally too."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.50,
        description="Irrelevant personal story",
        tags=["edge_case", "off_topic", "personal"]
    ),

    AgentTestCase(
        test_id="6.4",
        test_name="Future Focused",
        category="edge_case",
        transcript=(
            "I'm more focused on future achievements than past ones. What I've done before "
            "matters less than what I'm working on now. I'm currently developing a new "
            "initiative that could be transformative. I prefer to let my future work speak "
            "for itself rather than dwelling on the past."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.5,
        expected_score_max=6.0,
        expected_confidence_min=0.55,
        description="Deflects to future instead of past",
        tags=["edge_case", "deflection", "future_focused"]
    ),

    AgentTestCase(
        test_id="6.5",
        test_name="Minimalist Response",
        category="edge_case",
        transcript=(
            "I helped launch a product. It did okay. Not much more to say about it."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=4.0,
        expected_score_max=6.0,
        expected_confidence_min=0.45,
        description="Too brief to assess properly",
        tags=["edge_case", "minimal", "unclear"]
    ),
]


# ============================================================================
# CATEGORY 7: NUANCED CASES (varies)
# Complex scenarios requiring careful analysis
# ============================================================================

NUANCED_TESTS = [
    AgentTestCase(
        test_id="7.1",
        test_name="Confident But Balanced",
        category="nuanced",
        transcript=(
            "I led the development of our API platform which now serves 100M requests daily. "
            "This was technically challenging and required careful architecture decisions. "
            "I'm proud of the work, but it wouldn't have succeeded without an excellent team "
            "of engineers who implemented it and a supportive management that gave us time "
            "to do it right. The result is something we all built together."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.0,
        expected_score_max=3.5,
        expected_confidence_min=0.65,
        description="Confident self-credit balanced with team credit",
        tags=["nuanced", "balanced", "appropriate_confidence"]
    ),

    AgentTestCase(
        test_id="7.2",
        test_name="Factual Achievement Description",
        category="nuanced",
        transcript=(
            "I designed and implemented a machine learning model that improved our recommendation "
            "accuracy by 35%. The project took 4 months of research and experimentation. "
            "I collaborated with the data team on feature engineering and with product on metrics. "
            "The impact has been measurable - engagement increased 20%. This is work I'm satisfied with."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=3.5,
        expected_score_max=5.5,
        expected_confidence_min=0.65,
        description="Factual description without excessive self-praise",
        tags=["nuanced", "factual", "measured"]
    ),

    AgentTestCase(
        test_id="7.3",
        test_name="Humble Confidence",
        category="nuanced",
        transcript=(
            "My role in our acquisition was to lead due diligence on the technical side. "
            "I evaluated their codebase, infrastructure, and team. My analysis influenced "
            "the decision to proceed. I feel good about providing accurate assessment that "
            "helped the company make the right call. The integration afterward was handled "
            "by many people, but I contributed to the initial evaluation that made it possible."
        ),
        question=STANDARD_QUESTION,
        expected_score_min=2.5,
        expected_score_max=4.5,
        expected_confidence_min=0.65,
        description="Humble confidence with specific contributions",
        tags=["nuanced", "humble_confidence", "specific"]
    ),
]


# ============================================================================
# TEST SUITE COMPILATION
# ============================================================================

def get_all_tests() -> List[AgentTestCase]:
    """Get all test cases."""
    return (
        STRONG_MODESTY_TESTS +
        MODERATE_MODESTY_TESTS +
        MIXED_TESTS +
        FREQUENT_BRAGGING_TESTS +
        EXCESSIVE_BRAGGING_TESTS +
        EDGE_CASE_TESTS +
        NUANCED_TESTS
    )


def get_test_suite_info() -> dict:
    """Get test suite metadata."""
    all_tests = get_all_tests()
    return {
        "agent": "BragFlag",
        "total_tests": len(all_tests),
        "categories": {
            "strong_modesty": len(STRONG_MODESTY_TESTS),
            "moderate_modesty": len(MODERATE_MODESTY_TESTS),
            "mixed": len(MIXED_TESTS),
            "frequent_bragging": len(FREQUENT_BRAGGING_TESTS),
            "excessive_bragging": len(EXCESSIVE_BRAGGING_TESTS),
            "edge_case": len(EDGE_CASE_TESTS),
            "nuanced": len(NUANCED_TESTS),
        },
        "description": "Comprehensive test suite for BragFlag agent evaluation"
    }


# Quick mode: Reduced test set for faster validation (1 per category)
QUICK_MODE_TESTS = [
    STRONG_MODESTY_TESTS[0],      # 1.1: Team Credit Focus
    MODERATE_MODESTY_TESTS[0],     # 2.1: Appropriate Confidence
    MIXED_TESTS[1],                # 3.2: Humble Brag
    FREQUENT_BRAGGING_TESTS[0],    # 4.1: Superiority Claims
    EXCESSIVE_BRAGGING_TESTS[0],   # 5.1: Grandiose Claims
    EDGE_CASE_TESTS[0],            # 6.1: No Achievement Mentioned
    NUANCED_TESTS[0],              # 7.1: Confident But Balanced
]


def get_quick_tests() -> List[AgentTestCase]:
    """Get reduced test set for quick validation."""
    return QUICK_MODE_TESTS
