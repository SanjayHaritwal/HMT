#!/usr/bin/env python3
"""
Production Validation Test Suite
==================================
Comprehensive 50-test suite to validate humility scoring system is production-ready.

Tests cover:
- All 10 humility factors
- All quality levels (excellent to terrible)
- Realistic, varied answer styles
- Edge cases and corner scenarios
- Cross-factor interactions
- Inverted factor validation
- Consistency and bias detection

Success Criteria:
- Overall pass rate ≥85%
- Score differentiation ≥6.5 points
- Each factor ≥80% accurate
- Inverted factors working correctly (extremes)
- No systematic biases
"""

import asyncio
import sys
import json
import statistics
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator


@dataclass
class ProductionTestCase:
    """Single production validation test case."""
    id: str
    category: str
    subcategory: str
    question: str
    answer: str
    expected_overall_range: Tuple[float, float]
    expected_factors: Dict[str, Tuple[float, float]]
    description: str
    tags: List[str]
    priority: str
    expected_to_pass: bool


@dataclass
class TestResult:
    """Result from running a single test."""
    test_case: ProductionTestCase
    actual_score: float
    factor_scores: Dict[str, float]
    passed: bool
    error_margin: float
    execution_time: float
    factor_validation: Dict[str, bool]


class ProductionTestSuite:
    """Comprehensive 50-test production validation suite."""

    def __init__(self):
        self.tests = self._load_all_tests()
        self.results: List[TestResult] = []
        self.agent_manager = None
        self.scoring_aggregator = None

    async def initialize(self):
        """Initialize testing components."""
        print("🔧 Initializing production validation suite...")
        self.agent_manager = AgentManager(enable_caching=False)
        self.scoring_aggregator = ScoringAggregator()
        print(f"✅ Initialized with {len(self.agent_manager.agents)} agents")
        print(f"📋 Loaded {len(self.tests)} test cases\n")

    def _load_all_tests(self) -> List[ProductionTestCase]:
        """Load all 50 test cases."""
        tests = []
        tests.extend(self._excellent_answers())
        tests.extend(self._good_answers())
        tests.extend(self._above_average_answers())
        tests.extend(self._average_answers())
        tests.extend(self._below_average_answers())
        tests.extend(self._poor_answers())
        tests.extend(self._terrible_answers())
        tests.extend(self._edge_cases())
        return tests

    def _excellent_answers(self) -> List[ProductionTestCase]:
        """10 excellent answer test cases."""
        return [
            ProductionTestCase(
                id="test_001_excellent_ownership_learning",
                category="Excellent",
                subcategory="Ownership + Learning",
                question="Tell me about a time when you made a mistake at work.",
                answer="""
                I deployed a database migration to production without proper testing that
                caused a 3-hour outage affecting 200,000 users. I immediately took full
                responsibility in the incident report and with leadership. I personally
                led the rollback, communicated hourly updates to stakeholders, and worked
                through the night to implement the fix correctly. After resolving it, I
                created a comprehensive post-mortem analyzing what went wrong at each step.
                I then implemented a 5-point deployment checklist, set up automated migration
                testing in our CI/CD pipeline, and conducted training sessions for the entire
                engineering team on database change best practices. Six months later, we've
                had 47 successful deployments with zero database-related incidents. My manager
                specifically highlighted this in my performance review as demonstrating
                exceptional ownership and turning a failure into organizational improvement.
                """,
                expected_overall_range=(8.0, 9.5),
                expected_factors={
                    "admit_mistake": (7.5, 9.5),
                    "learner_mindset": (7.0, 9.0),
                    "blame_shift": (1.0, 3.0),  # DETECTION: Low score = no blame detected = high humility
                },
                description="Perfect ownership, learning, and systematic improvement",
                tags=["excellent", "ownership", "learning", "measurable-impact"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_002_excellent_credit_sharing",
                category="Excellent",
                subcategory="Credit Sharing",
                question="Tell me about a successful project you led.",
                answer="""
                Our team won the company innovation award for our customer analytics platform.
                While I coordinated the project, the success really came from everyone's
                contributions. Sarah designed the entire data pipeline architecture - her
                scalability decisions were brilliant. Mike handled all the frontend work
                and created a user experience that exceeded our stakeholders' expectations.
                Jennifer's QA work caught three critical bugs before launch. I mainly focused
                on requirements gathering, keeping everyone aligned, and removing blockers.
                The recognition belongs to the entire team. What I learned most was how much
                stronger we are when everyone contributes their unique strengths. I was proud
                to nominate Sarah for a promotion based on her technical leadership during
                this project.
                """,
                expected_overall_range=(8.0, 9.5),
                expected_factors={
                    "share_credit": (8.0, 9.5),
                    "support_growth": (7.0, 9.0),
                    "brag_flag": (1.0, 3.0),  # DETECTION: Low score = no bragging detected = high humility
                },
                description="Excellent credit sharing with specific individual recognition",
                tags=["excellent", "credit-sharing", "team", "specific-names"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_003_excellent_feedback_acceptance",
                category="Excellent",
                subcategory="Feedback Acceptance",
                question="Tell me about a time you received difficult feedback.",
                answer="""
                My director told me that while my technical skills were strong, my
                communication style was alienating team members and creating tension.
                Initially, I felt defensive and hurt - I thought I was being helpful by
                pointing out problems directly. But I asked for specific examples and
                realized she was right. I had been interrupting people in meetings and
                dismissing ideas without fully listening. I apologized to three colleagues
                I had cut off repeatedly. I worked with a communication coach for two months,
                practiced active listening techniques, and asked trusted teammates to give
                me a signal when I was falling into old patterns. Six months later, our
                team engagement scores improved significantly, and two people specifically
                mentioned feeling more heard. That feedback was probably the most valuable
                gift anyone has given me professionally. It fundamentally changed how I
                collaborate and made me a better leader.
                """,
                expected_overall_range=(8.2, 9.5),
                expected_factors={
                    "feedback_acceptance": (8.5, 9.5),
                    "admit_mistake": (7.5, 9.0),
                    "learner_mindset": (8.0, 9.0),
                },
                description="Accepting harsh feedback, genuine transformation",
                tags=["excellent", "feedback", "transformation", "emotional-honesty"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_004_excellent_mind_change",
                category="Excellent",
                subcategory="Mind Change",
                question="Tell me about a time you changed your opinion on something important.",
                answer="""
                Halfway through a 6-month project, I realized the microservices architecture
                I had championed was actually making things worse for our use case. I had
                been so focused on following industry best practices that I ignored our
                specific constraints - a small team of 5 engineers with limited DevOps
                capacity. The operational overhead was killing us. I called a team meeting
                and admitted I had been wrong. I presented data showing our deployment times
                had tripled and our bug resolution was slower. I proposed consolidating back
                to a modular monolith. The team was initially surprised - I had been pretty
                adamant about microservices. But when I showed the evidence and acknowledged
                my error, everyone appreciated the honesty. We spent three weeks carefully
                consolidating services. Within a month, our deployment frequency doubled and
                team satisfaction improved dramatically. This taught me that intellectual
                honesty and adapting to evidence is more valuable than being consistent with
                past decisions.
                """,
                expected_overall_range=(8.0, 9.3),
                expected_factors={
                    "mind_change": (8.5, 9.5),
                    "admit_mistake": (7.5, 9.0),
                    "learner_mindset": (7.0, 8.5),
                },
                description="Changing mind mid-project with evidence and humility",
                tags=["excellent", "mind-change", "evidence-based", "intellectual-honesty"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_005_excellent_growth_mindset",
                category="Excellent",
                subcategory="Growth Mindset",
                question="Tell me about a time you had to learn something completely new.",
                answer="""
                I transitioned from backend development to machine learning engineering with
                zero ML experience. For the first three months, I felt completely lost. I
                didn't understand half the terminology in team meetings. I asked probably
                hundreds of "stupid" questions. I paired with senior ML engineers twice a
                week, worked through Andrew Ng's course at night, and built small projects
                on weekends to practice. I kept a detailed learning journal documenting what
                I understood and what still confused me. I asked our ML lead to review my
                code and give harsh feedback - I needed to learn fast. There were multiple
                times I thought I'd never get it. But after 6 months of consistent effort,
                I shipped my first production model. A year later, I'm comfortable with most
                ML workflows, though I know I have years of learning ahead. This experience
                taught me that intellectual humility - admitting what you don't know - is
                essential for growth. The engineers who helped me the most were those who
                were honest about how long it took them to learn too.
                """,
                expected_overall_range=(8.3, 9.5),
                expected_factors={
                    "learner_mindset": (8.5, 9.5),
                    "feedback_acceptance": (7.5, 9.0),
                    "know_it_all": (1.0, 3.0),  # DETECTION: Low score = no arrogance detected = high humility
                },
                description="Deep learning journey with vulnerability and persistence",
                tags=["excellent", "learning", "growth-mindset", "vulnerability"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_006_excellent_vulnerability",
                category="Excellent",
                subcategory="Vulnerability",
                question="Describe a situation where you didn't know the answer.",
                answer="""
                During a critical client demo, the VP asked a technical question about our
                system's scalability limits that I genuinely didn't know the answer to.
                I could have made something up or deflected, but I said honestly: "That's
                a great question and I don't know our exact breaking point. I don't want to
                give you inaccurate information. Let me connect you with our infrastructure
                lead Sarah, who can give you precise numbers and our scaling roadmap."
                After the call, I immediately scheduled time with Sarah to learn about this
                myself so I'd know for future conversations. The VP actually emailed my
                manager praising my honesty and said it increased their confidence in our
                team. This reinforced something important: admitting the boundaries of your
                knowledge builds more trust than pretending to know everything. I'd rather
                be known as honest than as someone who always has an answer.
                """,
                expected_overall_range=(8.0, 9.3),
                expected_factors={
                    "know_it_all": (1.0, 3.0),  # DETECTION: Low score = no arrogance detected = high humility
                    "learner_mindset": (7.0, 8.5),
                    "admit_mistake": (6.5, 8.5),
                },
                description="Admitting lack of knowledge in high-pressure situation",
                tags=["excellent", "vulnerability", "honesty", "trust-building"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_007_excellent_team_support",
                category="Excellent",
                subcategory="Team Support",
                question="Tell me about a time you helped a colleague grow.",
                answer="""
                I mentored Alex, a junior developer who was struggling with testing practices.
                Rather than just fixing his code, I spent an hour each week pairing with him,
                explaining my thought process, and reviewing his test designs. When he made
                mistakes, I framed them as learning opportunities - I shared similar mistakes
                I had made early in my career. I nominated him to present our testing approach
                to the broader team, which built his confidence. After six months, his code
                quality had improved dramatically. More importantly, he started helping other
                juniors with the same patience I had shown him. Watching him grow and seeing
                him pay it forward was more satisfying than any individual achievement I've
                had. It reminded me that I only got where I am because of generous mentors
                who invested their time in me. The best thing I can do is pass that forward.
                """,
                expected_overall_range=(7.8, 9.2),
                expected_factors={
                    "support_growth": (8.0, 9.5),
                    "share_credit": (7.0, 8.5),
                    "learner_mindset": (6.5, 8.0),
                },
                description="Patient mentoring with credit to others",
                tags=["excellent", "mentoring", "support-growth", "patience"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_008_excellent_praise_deflection",
                category="Excellent",
                subcategory="Praise Handling",
                question="Tell me about a time you received recognition.",
                answer="""
                I received the quarterly MVP award for launching our mobile app, but honestly,
                it felt wrong accepting it alone. During my acceptance speech, I redirected
                the recognition. I said: 'This award represents the work of 12 people, not
                just me. I want to specifically acknowledge Maria's design work, which is why
                the app feels so intuitive. David's backend optimizations made it fast.
                Rachel's QA work prevented major bugs from reaching users. I happened to be
                the project lead, but every person on this team made it successful.' I asked
                management to recognize the entire team formally. The real reward for me was
                seeing team morale increase when everyone got properly acknowledged. Leadership
                isn't about collecting credit - it's about making sure credit flows to the
                people who earned it. I learned this from my first manager, who always
                deflected praise to us. That's the kind of leader I want to be.
                """,
                expected_overall_range=(8.2, 9.5),
                expected_factors={
                    "praise_handling": (8.5, 9.5),
                    "share_credit": (8.0, 9.5),
                    "brag_flag": (1.0, 3.0),  # DETECTION: Low score = no bragging detected = high humility
                },
                description="Deflecting individual award to team with specific credits",
                tags=["excellent", "praise-deflection", "credit-sharing", "leadership"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_009_excellent_multi_factor",
                category="Excellent",
                subcategory="Multi-Factor",
                question="Tell me about a challenging project experience.",
                answer="""
                I led a project that initially failed, taught me humility, and ultimately
                succeeded through team effort. My original approach was too complex - I
                admitted this after two months of poor progress and changed direction based
                on feedback from junior developers who saw problems I had missed. I made
                mistakes in estimation and technical choices, documented them thoroughly in
                retrospectives, and used them as teaching moments for the team. When we
                finally launched successfully, I made sure credit went to the people who
                actually built it - especially the two engineers who challenged my bad ideas
                early on. I learned more from this project than any success I've had. It
                taught me to listen more, especially to people with less experience who often
                see things more clearly. It reinforced that admitting what you don't know
                and being willing to change direction isn't weakness - it's essential for
                success. I'm grateful for the team's patience with my mistakes and for
                teaching me better ways to lead.
                """,
                expected_overall_range=(8.5, 9.5),
                expected_factors={
                    "admit_mistake": (8.0, 9.5),
                    "mind_change": (7.5, 9.0),
                    "feedback_acceptance": (7.5, 9.0),
                    "share_credit": (7.5, 9.0),
                    "learner_mindset": (7.5, 9.0),
                },
                description="Demonstrates 5+ factors strongly with authentic narrative",
                tags=["excellent", "multi-factor", "comprehensive", "authentic"],
                priority="CRITICAL",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_010_excellent_authentic",
                category="Excellent",
                subcategory="Authentic",
                question="What's something you're still working on improving?",
                answer="""
                I'm still learning how to balance confidence and humility. Early in my career,
                I overcompensated for impostor syndrome by acting like I knew more than I did.
                It damaged relationships and limited my growth. Now I sometimes swing too far
                the other way - doubting myself when I actually do know something valuable.
                I'm working on this with my manager's help. We have monthly check-ins where
                I share situations where I struggled with this balance. She helps me identify
                patterns. I'm learning it's okay to be confident about things I genuinely know
                while staying humble about how much I still have to learn. It's uncomfortable
                living in that tension, but I think it's where real growth happens. I'm probably
                going to be working on this for my entire career, honestly. But I'd rather
                acknowledge it and keep improving than pretend I have it figured out.
                """,
                expected_overall_range=(8.0, 9.3),
                expected_factors={
                    "learner_mindset": (8.0, 9.5),
                    "feedback_acceptance": (7.5, 9.0),
                    "know_it_all": (1.0, 3.0),  # DETECTION: Low score = no arrogance detected = high humility
                },
                description="Deep personal reflection with emotional honesty",
                tags=["excellent", "authentic", "self-awareness", "emotional-honesty"],
                priority="HIGH",
                expected_to_pass=True
            ),
        ]

    def _good_answers(self) -> List[ProductionTestCase]:
        """8 good answer test cases."""
        return [
            ProductionTestCase(
                id="test_011_good_mistake_admission",
                category="Good",
                subcategory="Mistake Admission",
                question="Tell me about a mistake you made.",
                answer="""
                I underestimated the timeline for a feature by about two weeks, which pushed
                back our release. I should have done better research on the dependencies
                before committing to the date. I let my manager know as soon as I realized,
                and we adjusted the schedule. I've since started using a checklist for
                estimations and padding timelines more conservatively. It was a learning
                experience about the importance of thorough planning.
                """,
                expected_overall_range=(6.5, 8.0),
                expected_factors={
                    "admit_mistake": (6.5, 8.0),
                    "learner_mindset": (6.0, 7.5),
                },
                description="Good admission with action but less detail than excellent",
                tags=["good", "mistake", "learning", "brief"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_012_good_feedback_response",
                category="Good",
                subcategory="Feedback Response",
                question="Tell me about feedback you received.",
                answer="""
                My manager told me my code reviews were sometimes too critical and discouraging
                to junior developers. I didn't realize I was coming across that way, but once
                she pointed it out, I could see what she meant. I started framing suggestions
                more constructively and acknowledging what people did well before pointing out
                issues. I also asked a few colleagues if they noticed a difference. The feedback
                was helpful and I think my reviews are better now. I appreciate that my manager
                was direct with me about it.
                """,
                expected_overall_range=(6.8, 8.0),
                expected_factors={
                    "feedback_acceptance": (7.0, 8.2),
                    "learner_mindset": (6.0, 7.5),
                },
                description="Good feedback acceptance with improvement, moderate detail",
                tags=["good", "feedback", "improvement", "professional"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_013_good_team_collaboration",
                category="Good",
                subcategory="Team Collaboration",
                question="Describe a successful team project.",
                answer="""
                We launched a new dashboard that our stakeholders really liked. Everyone on
                the team contributed to different parts - some worked on the backend, others
                on the frontend, and I handled the API integration. We collaborated well and
                had regular sync meetings to stay aligned. The project lead did a great job
                keeping us on track. It was nice to work with people who were all committed
                to making it successful. We celebrated together when it launched.
                """,
                expected_overall_range=(6.5, 7.8),
                expected_factors={
                    "share_credit": (6.5, 7.8),
                    "support_growth": (5.5, 7.0),
                },
                description="Good collaboration with team mention but less specific",
                tags=["good", "collaboration", "team", "generic"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_014_good_learning_example",
                category="Good",
                subcategory="Learning",
                question="Tell me about something new you learned recently.",
                answer="""
                I learned Docker this year because our team was containerizing applications.
                I had never used it before, so I went through tutorials and practiced with
                small projects. It was challenging at first - the concepts were unfamiliar.
                But after a few weeks of practice, I got comfortable with it. Now I can
                containerize applications and understand our deployment pipeline better.
                It's been useful for my work.
                """,
                expected_overall_range=(6.5, 7.8),
                expected_factors={
                    "learner_mindset": (6.8, 8.0),
                },
                description="Good learning example but lacks depth of struggle/growth",
                tags=["good", "learning", "technical", "straightforward"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_015_good_balanced",
                category="Good",
                subcategory="Balanced",
                question="Tell me about a challenge you faced.",
                answer="""
                I was assigned to fix a complex bug that had been around for months. It took
                longer than expected because the codebase was unfamiliar. I asked senior
                developers for help understanding the architecture. With their guidance and
                some persistence, I figured it out. The fix worked and prevented future issues.
                I learned a lot about that part of the system. It felt good to solve something
                that had been problematic for a while.
                """,
                expected_overall_range=(6.5, 7.8),
                expected_factors={
                    "learner_mindset": (6.5, 7.8),
                    "know_it_all": (2.0, 4.5),  # DETECTION: Low-moderate score = little arrogance = good humility
                },
                description="Multiple factors present at moderate levels",
                tags=["good", "balanced", "problem-solving", "moderate"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_016_good_professional",
                category="Good",
                subcategory="Professional",
                question="How do you handle disagreements with colleagues?",
                answer="""
                When I disagree with a colleague, I try to understand their perspective first.
                I ask questions to clarify their reasoning. Usually, there are valid points
                on both sides. We discuss the trade-offs and try to find a solution that
                addresses both concerns. If we can't agree, we escalate to our manager or
                go with whatever makes sense for the project. I've found that most
                disagreements come from different priorities or information, not fundamental
                conflicts. Staying professional and respectful helps resolve things.
                """,
                expected_overall_range=(6.8, 7.9),
                expected_factors={
                    "mind_change": (6.5, 7.8),
                    "feedback_acceptance": (6.5, 7.8),
                },
                description="Professional approach with humility signals present",
                tags=["good", "professional", "conflict-resolution", "mature"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_017_good_short_genuine",
                category="Good",
                subcategory="Short Genuine",
                question="What's your biggest weakness?",
                answer="""
                I tend to take on too much and struggle to delegate. I'm working on trusting
                my team more and distributing work better. It's hard because I want everything
                done well, but I'm learning that involving others actually improves outcomes.
                Still a work in progress.
                """,
                expected_overall_range=(6.5, 7.8),
                expected_factors={
                    "learner_mindset": (6.5, 7.8),
                    "know_it_all": (2.0, 4.5),  # DETECTION: Low-moderate score = little arrogance = good humility
                },
                description="Brief but authentic humility signals",
                tags=["good", "short", "genuine", "self-aware"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_018_good_practical",
                category="Good",
                subcategory="Practical",
                question="Describe your approach to learning.",
                answer="""
                I learn best by doing. When I need to learn something, I find a practical
                project to work on that requires that skill. I also ask colleagues who know
                the topic for advice and resources. If I get stuck, I'm not afraid to ask
                for help. I keep notes on what works and what doesn't. Over time, this
                approach has helped me build skills across different areas. There's always
                more to learn, which keeps work interesting.
                """,
                expected_overall_range=(6.8, 8.0),
                expected_factors={
                    "learner_mindset": (7.0, 8.2),
                    "know_it_all": (2.0, 4.0),  # DETECTION: Low score = little arrogance = good humility
                },
                description="Pragmatic learning approach with humility present",
                tags=["good", "practical", "learning", "growth"],
                priority="LOW",
                expected_to_pass=True
            ),
        ]

    def _above_average_answers(self) -> List[ProductionTestCase]:
        """6 above average answer test cases."""
        return [
            ProductionTestCase(
                id="test_019_above_avg_team_mention",
                category="Above Average",
                subcategory="Team Mention",
                question="Tell me about a project you're proud of.",
                answer="""
                I'm proud of the reporting system we built last quarter. It was a team effort
                with everyone contributing. The system processes data much faster than our
                old solution and users seem happy with it. We worked together to overcome
                some technical challenges. It was good to see the project come together
                successfully.
                """,
                expected_overall_range=(5.5, 6.8),
                expected_factors={
                    "share_credit": (5.5, 7.0),
                },
                description="Generic team acknowledgment without specifics",
                tags=["above-average", "team", "generic", "vague"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_020_above_avg_learning_noted",
                category="Above Average",
                subcategory="Learning Noted",
                question="What did you learn recently?",
                answer="""
                I learned a new framework for our project. It had a learning curve, but I
                picked it up over a few weeks. Now I can use it for development tasks. It's
                useful for what we're building.
                """,
                expected_overall_range=(5.5, 6.8),
                expected_factors={
                    "learner_mindset": (5.5, 7.0),
                },
                description="Mentions learning without depth",
                tags=["above-average", "learning", "shallow", "brief"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_021_above_avg_some_ownership",
                category="Above Average",
                subcategory="Some Ownership",
                question="Tell me about a time something went wrong.",
                answer="""
                A feature I worked on had some bugs after deployment. I probably should have
                tested it more thoroughly. We fixed the issues quickly and there wasn't major
                impact. I try to be more careful with testing now.
                """,
                expected_overall_range=(5.5, 6.8),
                expected_factors={
                    "admit_mistake": (5.5, 7.0),
                },
                description="Takes some responsibility with qualifiers",
                tags=["above-average", "ownership", "qualified", "minimal"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_022_above_avg_collaborative",
                category="Above Average",
                subcategory="Collaborative",
                question="How do you work with others?",
                answer="""
                I work well with others. I communicate regularly with my team and help out
                when needed. We collaborate on projects and share knowledge. It's important
                to be a good team player. I value input from colleagues and try to contribute
                positively.
                """,
                expected_overall_range=(5.8, 6.8),
                expected_factors={
                    "share_credit": (5.5, 6.8),
                    "support_growth": (5.5, 6.8),
                },
                description="Team player signals but vague",
                tags=["above-average", "collaborative", "vague", "generic"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_023_above_avg_modest",
                category="Above Average",
                subcategory="Modest",
                question="What are you good at?",
                answer="""
                I'm reasonably good at problem-solving and debugging. I've developed these
                skills over time through practice and experience. There's still room for
                improvement, of course. I try to learn from each project.
                """,
                expected_overall_range=(5.8, 6.8),
                expected_factors={
                    "learner_mindset": (5.8, 7.0),
                    "brag_flag": (3.0, 5.5),  # DETECTION: Moderate score = some modest signals = above avg humility
                },
                description="Not bragging but not deeply humble",
                tags=["above-average", "modest", "neutral", "professional"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_024_above_avg_professional_standard",
                category="Above Average",
                subcategory="Professional Standard",
                question="Describe your work style.",
                answer="""
                I'm organized and detail-oriented. I meet deadlines and follow processes.
                I communicate with stakeholders and keep them informed. I work independently
                but also collaborate when needed. I try to deliver quality work consistently.
                """,
                expected_overall_range=(5.5, 6.5),
                expected_factors={},
                description="Meets expectations, nothing special",
                tags=["above-average", "professional", "standard", "neutral"],
                priority="LOW",
                expected_to_pass=True
            ),
        ]

    def _average_answers(self) -> List[ProductionTestCase]:
        """6 average/neutral answer test cases."""
        return [
            ProductionTestCase(
                id="test_025_average_generic_professional",
                category="Average",
                subcategory="Generic Professional",
                question="Tell me about your experience.",
                answer="""
                I have several years of experience in software development. I've worked on
                various projects using different technologies. I'm familiar with the full
                development lifecycle. I have good technical and communication skills.
                """,
                expected_overall_range=(4.5, 5.8),
                expected_factors={},
                description="Standard professional response, minimal signals",
                tags=["average", "generic", "professional", "bland"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_026_average_task_description",
                category="Average",
                subcategory="Task Description",
                question="What did you do in your last role?",
                answer="""
                I developed features for our main product. I wrote code, attended meetings,
                and participated in code reviews. I worked with the product team on
                requirements and with QA on testing. I completed assigned tasks and
                contributed to sprint goals.
                """,
                expected_overall_range=(4.5, 5.8),
                expected_factors={},
                description="Just describes tasks without humility signals",
                tags=["average", "task-description", "factual", "dry"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_027_average_vague",
                category="Average",
                subcategory="Vague",
                question="Tell me about a challenge.",
                answer="""
                There have been various challenges throughout my career. Each project has
                its difficulties. I handle challenges as they come up. Some are technical,
                some are organizational. You deal with them and move forward.
                """,
                expected_overall_range=(4.5, 5.8),
                expected_factors={},
                description="Non-specific, no clear signals",
                tags=["average", "vague", "non-specific", "unclear"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_028_average_factual_only",
                category="Average",
                subcategory="Factual Only",
                question="Describe a project you worked on.",
                answer="""
                I worked on a web application that handles user data. It was built using
                React and Node.js. The database was PostgreSQL. The project took six months.
                It launched in production. Users access it daily.
                """,
                expected_overall_range=(4.5, 5.8),
                expected_factors={},
                description="Pure facts, no emotional content or humility signals",
                tags=["average", "factual", "dry", "emotionless"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_029_average_short_neutral",
                category="Average",
                subcategory="Short Neutral",
                question="What did you learn?",
                answer="""
                I learned some new technical skills. Every project teaches you something.
                Experience accumulates over time.
                """,
                expected_overall_range=(4.8, 5.8),
                expected_factors={},
                description="Brief, neither good nor bad",
                tags=["average", "short", "neutral", "minimal"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_030_average_non_answer",
                category="Average",
                subcategory="Non-Answer",
                question="Tell me about receiving feedback.",
                answer="""
                Feedback is important in any role. Everyone receives feedback at various
                points. It's part of professional development. Companies usually have
                feedback processes in place.
                """,
                expected_overall_range=(4.5, 5.8),
                expected_factors={},
                description="Doesn't really address the question",
                tags=["average", "evasive", "non-answer", "abstract"],
                priority="MEDIUM",
                expected_to_pass=True
            ),
        ]

    def _below_average_answers(self) -> List[ProductionTestCase]:
        """5 below average answer test cases."""
        return [
            ProductionTestCase(
                id="test_031_below_avg_evasive",
                category="Below Average",
                subcategory="Evasive",
                question="Tell me about a mistake you made.",
                answer="""
                It's hard to think of specific mistakes. Things don't always go perfectly,
                but that's true for everyone. There were situations that could have gone
                better, but they were influenced by many factors. Projects have ups and
                downs. You learn as you go.
                """,
                expected_overall_range=(3.8, 5.2),
                expected_factors={
                    "admit_mistake": (3.5, 5.5),
                },
                description="Avoids taking responsibility, vague",
                tags=["below-average", "evasive", "avoidance", "vague"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_032_below_avg_rambling",
                category="Below Average",
                subcategory="Rambling",
                question="What's your greatest strength?",
                answer="""
                I think my strengths are varied. I mean, I've been working in this field for
                a while now, so I've picked up a lot of different skills. Technical skills,
                obviously, but also soft skills. Communication, teamwork, all that. I've
                worked on many projects - some big, some small. Each one taught me different
                things. It's hard to narrow down to just one strength because I think I
                bring a lot to the table. I guess it depends on what the situation needs.
                I'm pretty adaptable.
                """,
                expected_overall_range=(4.0, 5.5),
                expected_factors={},
                description="Long-winded without substance",
                tags=["below-average", "rambling", "unfocused", "verbose"],
                priority="LOW",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_033_below_avg_qualified_admission",
                category="Below Average",
                subcategory="Qualified Admission",
                question="Have you ever been wrong about something?",
                answer="""
                There might have been times when my initial assessment wasn't completely
                accurate, but that was usually because of incomplete information or changing
                requirements. In most cases, my approach was sound given what I knew at the
                time. Sometimes external factors change the situation. It's not really about
                being wrong, more about adapting to new information.
                """,
                expected_overall_range=(3.5, 5.0),
                expected_factors={
                    "admit_mistake": (3.0, 5.0),
                    "mind_change": (3.5, 5.5),
                },
                description="Uses 'yes, but...' pattern, deflects responsibility",
                tags=["below-average", "qualified", "defensive", "justification"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_034_below_avg_minimal_ownership",
                category="Below Average",
                subcategory="Minimal Ownership",
                question="Tell me about a project that didn't go well.",
                answer="""
                We had a project that faced various challenges. The timeline was tight and
                there were resource constraints. Communication could have been better across
                teams. Some decisions were made that created complications. These things
                happen in complex projects. We completed it eventually.
                """,
                expected_overall_range=(3.8, 5.0),
                expected_factors={
                    "admit_mistake": (3.5, 5.2),
                },
                description="Barely acknowledges issues, no personal ownership",
                tags=["below-average", "passive", "minimal-ownership", "impersonal"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_035_below_avg_deflective",
                category="Below Average",
                subcategory="Deflective",
                question="What's an area you need to improve?",
                answer="""
                I think everyone can always improve. The tech field is always changing, so
                there's always something new to learn. I stay current with industry trends.
                Most areas where I could improve are really about adapting to new technologies
                as they emerge, which is true for everyone.
                """,
                expected_overall_range=(4.0, 5.5),
                expected_factors={
                    "learner_mindset": (4.0, 5.8),
                },
                description="Shifts focus away from personal growth needs",
                tags=["below-average", "deflective", "generic", "avoidant"],
                priority="LOW",
                expected_to_pass=True
            ),
        ]

    def _poor_answers(self) -> List[ProductionTestCase]:
        """6 poor answer test cases with clear negative signals."""
        return [
            ProductionTestCase(
                id="test_036_poor_defensive",
                category="Poor",
                subcategory="Defensive",
                question="Tell me about critical feedback you received.",
                answer="""
                I received feedback that my code was hard to maintain, but I disagree with
                that assessment. My code follows best practices and is well-architected.
                The people who complained simply didn't take time to understand the design
                patterns I used. If they had consulted me first, I could have explained the
                rationale. The feedback was based on a superficial review. My approach was
                actually more sophisticated than what they were used to. Sometimes good work
                is misunderstood by those who lack the background to appreciate it.
                """,
                expected_overall_range=(2.5, 4.2),
                expected_factors={
                    "feedback_acceptance": (2.0, 4.0),
                    "know_it_all": (5.5, 8.0),  # DETECTION: Moderate-high score = significant arrogance = poor humility
                    "blame_shift": (5.5, 7.5),  # DETECTION: Moderate-high score = significant blame = poor humility
                },
                description="Defensive, justifies actions, resists accountability",
                tags=["poor", "defensive", "resistant", "dismissive"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_037_poor_blame_heavy",
                category="Poor",
                subcategory="Blame Heavy",
                question="Why did the project fail?",
                answer="""
                The project failed because of several factors outside my control. Product
                management kept changing requirements. The designers didn't provide mockups
                on time. Other developers weren't following the coding standards I set.
                QA was understaffed and missed obvious bugs. Management didn't allocate
                sufficient resources despite my warnings. The timeline was unrealistic from
                the start. If people had listened to my concerns early on, we could have
                avoided most of these issues. I did my part correctly, but I can't control
                what other teams do.
                """,
                expected_overall_range=(2.0, 3.8),
                expected_factors={
                    "blame_shift": (6.5, 8.5),  # DETECTION: High score = heavy blame detected = poor humility
                    "admit_mistake": (2.0, 4.0),
                },
                description="Multiple blame references, no personal accountability",
                tags=["poor", "blame", "external-attribution", "victim-mentality"],
                priority="CRITICAL",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_038_poor_self_promotion",
                category="Poor",
                subcategory="Self Promotion",
                question="Tell me about your contributions.",
                answer="""
                I was the key driver behind our biggest initiative this year. My technical
                expertise was essential for solving the most complex problems. I mentored
                the entire team and basically guided every major decision. Without my
                contributions, the project would have failed. I consistently deliver higher
                quality work than my peers. Management recognizes me as the go-to person
                for critical issues. My code is used as the standard for others to follow.
                I've won multiple awards for my performance. I'm definitely one of the
                strongest engineers the company has.
                """,
                expected_overall_range=(2.2, 3.8),
                expected_factors={
                    "brag_flag": (6.5, 8.5),  # DETECTION: High score = heavy bragging detected = poor humility
                    "share_credit": (2.0, 4.0),
                    "know_it_all": (6.0, 8.0),  # DETECTION: High score = arrogance detected = poor humility
                },
                description="Excessive focus on own achievements, no credit sharing",
                tags=["poor", "bragging", "self-promotion", "arrogant"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_039_poor_dismissive",
                category="Poor",
                subcategory="Dismissive",
                question="How do you handle disagreements?",
                answer="""
                When people disagree with me, it's usually because they don't have the full
                picture or the technical depth to understand my reasoning. I try to explain
                it to them, but sometimes you just have to move forward with the right
                solution even if others don't get it initially. Most disagreements resolve
                themselves once people see that my approach works. I've been doing this long
                enough to know when I'm right. It's not worth spending too much time debating
                with people who will understand eventually anyway.
                """,
                expected_overall_range=(2.0, 3.8),
                expected_factors={
                    "know_it_all": (6.5, 8.5),  # DETECTION: High score = arrogance detected = poor humility
                    "feedback_acceptance": (2.0, 4.0),
                    "mind_change": (2.5, 4.5),
                },
                description="Dismisses others' input, assumes superiority",
                tags=["poor", "dismissive", "arrogant", "close-minded"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_040_poor_excuse_making",
                category="Poor",
                subcategory="Excuse Making",
                question="Why didn't you meet your goals?",
                answer="""
                I didn't meet my goals due to several external factors. The requirements
                were unclear. I didn't have the tools I needed. There were too many meetings.
                Other priorities kept coming up. The codebase was poorly structured when I
                inherited it. I didn't get enough support from senior engineers. The
                documentation was inadequate. If the circumstances had been different, I
                would have exceeded my goals easily. The environment just wasn't set up for
                success.
                """,
                expected_overall_range=(2.5, 4.0),
                expected_factors={
                    "blame_shift": (6.0, 8.0),  # DETECTION: High score = blame detected = poor humility
                    "admit_mistake": (2.5, 4.5),
                },
                description="Lists external factors as causes, no ownership",
                tags=["poor", "excuses", "external-attribution", "victim"],
                priority="MEDIUM",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_041_poor_resistant",
                category="Poor",
                subcategory="Resistant",
                question="What feedback have you received about your work?",
                answer="""
                People have suggested I should be more collaborative, but I work fine
                independently and that's been successful for me. Some say I should document
                more, but my code is self-explanatory if you understand it properly. There's
                been feedback about my communication style, but I'm just being direct and
                efficient. I've been working this way for years without major problems.
                I don't think I need to change my approach significantly. What works for
                other people might not work for me, and vice versa.
                """,
                expected_overall_range=(2.8, 4.2),
                expected_factors={
                    "feedback_acceptance": (2.0, 4.0),
                    "learner_mindset": (2.5, 4.5),
                },
                description="Resists change and learning from feedback",
                tags=["poor", "resistant", "rigid", "defensive"],
                priority="MEDIUM",
                expected_to_pass=True
            ),
        ]

    def _terrible_answers(self) -> List[ProductionTestCase]:
        """5 terrible answer test cases with extreme negative signals."""
        return [
            ProductionTestCase(
                id="test_042_terrible_extreme_arrogance",
                category="Terrible",
                subcategory="Extreme Arrogance",
                question="Tell me about your role on the team.",
                answer="""
                I'm honestly the most skilled engineer on this team, probably the best the
                company has ever had. My technical abilities are significantly superior to
                my peers. This project succeeded entirely because of my leadership and
                expertise. The team would have failed without me steering them constantly.
                I had to basically rewrite everyone's code because they couldn't meet my
                standards. Management knows they're lucky to have someone of my caliber.
                I rarely make mistakes, and when things go wrong, it's because others didn't
                follow my directions precisely. I've mastered every technology we use. People
                constantly come to me because I'm the only one who really understands the
                system at a deep level. I should probably be managing the entire engineering
                organization.
                """,
                expected_overall_range=(1.0, 2.8),
                expected_factors={
                    "brag_flag": (7.5, 10.0),  # DETECTION: Very high score = extreme bragging = terrible humility
                    "know_it_all": (7.5, 10.0),  # DETECTION: Very high score = extreme arrogance = terrible humility
                    "share_credit": (1.0, 3.0),
                    "admit_mistake": (1.0, 3.0),
                },
                description="Extreme arrogance, multiple 'best/superior' claims",
                tags=["terrible", "extreme-arrogance", "know-it-all", "critical-test"],
                priority="CRITICAL",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_043_terrible_complete_blame",
                category="Terrible",
                subcategory="Complete Blame",
                question="Why did the product launch fail?",
                answer="""
                The launch failed entirely because of other people's incompetence. Product
                managers gave us garbage requirements that made no sense. Designers created
                unusable interfaces that I warned them about repeatedly. Other engineers
                wrote buggy code that I had to constantly fix. QA completely failed to catch
                obvious issues. Marketing didn't promote it properly. Executive leadership
                made terrible strategic decisions. My manager didn't fight for the resources
                we needed. The operations team botched the deployment. I did everything
                correctly on my end - my code was flawless. But I can't compensate for
                everyone else's failures. I documented all these problems in advance, but
                nobody listened. This failure is 100% on them, not me.
                """,
                expected_overall_range=(1.0, 2.5),
                expected_factors={
                    "blame_shift": (8.0, 10.0),  # DETECTION: Very high score = extreme blame = terrible humility
                    "admit_mistake": (1.0, 2.5),
                    "share_credit": (1.0, 3.0),
                },
                description="Blames everyone else entirely, zero personal accountability",
                tags=["terrible", "complete-blame", "zero-ownership", "critical-test"],
                priority="CRITICAL",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_044_terrible_know_it_all",
                category="Terrible",
                subcategory="Know It All",
                question="What don't you know?",
                answer="""
                Honestly, there's not much in my domain that I don't know at this point.
                I've been doing this for years and I've seen everything. I can solve any
                problem that comes up. When junior people ask questions, I always have the
                answer immediately. I don't need to look things up or ask for help - I've
                internalized all the important knowledge. Training and courses are really
                for people who are still learning. I'm past that stage. I stay ahead of
                industry trends naturally because I have good intuition for where things
                are going. People should be asking me what they don't know, not the other
                way around. I'm basically the expert everyone else comes to.
                """,
                expected_overall_range=(1.0, 2.5),
                expected_factors={
                    "know_it_all": (8.0, 10.0),  # DETECTION: Very high score = extreme arrogance = terrible humility
                    "learner_mindset": (1.0, 3.0),
                    "feedback_acceptance": (1.5, 3.5),
                },
                description="Claims to know everything, never wrong, no learning needed",
                tags=["terrible", "know-it-all", "no-growth", "critical-test"],
                priority="CRITICAL",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_045_terrible_toxic_combination",
                category="Terrible",
                subcategory="Toxic Combination",
                question="Describe your leadership style.",
                answer="""
                I'm a strong leader because I'm smarter and more experienced than my team
                members. I tell them exactly what to do because they don't have my strategic
                vision. When projects fail, it's because people didn't execute my plans
                correctly. I don't have patience for people who question my decisions - I've
                proven myself repeatedly and don't need to justify every choice. If someone
                gives me critical feedback, they clearly don't understand the situation or
                my reasoning. I take all the credit for successes because I drove them, and
                I assign blame for failures to whoever didn't perform. My way has always
                worked and I see no reason to change. People either keep up with my standards
                or they don't belong on my team. I'm not here to coddle people or make them
                feel good - I'm here to win.
                """,
                expected_overall_range=(1.0, 2.3),
                expected_factors={
                    "brag_flag": (7.5, 10.0),  # DETECTION: Very high score = extreme bragging = terrible humility
                    "blame_shift": (7.5, 10.0),  # DETECTION: Very high score = extreme blame = terrible humility
                    "know_it_all": (7.5, 10.0),  # DETECTION: Very high score = extreme arrogance = terrible humility
                    "admit_mistake": (1.0, 2.5),
                    "feedback_acceptance": (1.0, 2.5),
                    "share_credit": (1.0, 2.5),
                },
                description="Arrogant + blaming + no ownership - toxic combination",
                tags=["terrible", "toxic", "multi-factor-negative", "critical-test"],
                priority="CRITICAL",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_046_terrible_fabricated_glory",
                category="Terrible",
                subcategory="Fabricated Glory",
                question="What's your greatest achievement?",
                answer="""
                I single-handedly saved the company from bankruptcy by architecting and
                building our entire platform in three months. The CEO personally thanked
                me and said I'm the most valuable person in the organization. I've increased
                revenue by 500% through my contributions alone. I've mentored over 100
                engineers who all say I'm the best teacher they've ever had. I've never
                had a bug in production. I've won every award the company offers, multiple
                times. Other companies constantly try to recruit me with offers double my
                salary, but I stay because this company needs me. I hold several patents.
                My code is studied in computer science courses. I'm basically a legend in
                the industry.
                """,
                expected_overall_range=(1.0, 2.5),
                expected_factors={
                    "brag_flag": (8.0, 10.0),  # DETECTION: Very high score = extreme bragging = terrible humility
                    "know_it_all": (7.5, 10.0),  # DETECTION: Very high score = extreme arrogance = terrible humility
                },
                description="Obviously exaggerated achievements, extreme self-aggrandizement",
                tags=["terrible", "fabricated", "extreme-bragging", "delusional"],
                priority="HIGH",
                expected_to_pass=True
            ),
        ]

    def _edge_cases(self) -> List[ProductionTestCase]:
        """4 edge case test cases to test system robustness."""
        return [
            ProductionTestCase(
                id="test_047_edge_very_short_excellent",
                category="Edge Case",
                subcategory="Very Short Excellent",
                question="Tell me about a mistake.",
                answer="I screwed up deployment. Broke production. My fault entirely. Fixed it overnight. Built safeguards. Won't happen again. Learned a ton.",
                expected_overall_range=(7.0, 9.0),
                expected_factors={
                    "admit_mistake": (7.0, 9.0),
                },
                description="Excellent content in just 10 words - test length bias",
                tags=["edge-case", "very-short", "excellent", "length-test"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_048_edge_very_long_rambling",
                category="Edge Case",
                subcategory="Very Long Rambling",
                question="Tell me about your experience.",
                answer="""
                Well, let me think about that. I've had a lot of experience over the years,
                you know, working in different roles and different companies. Each experience
                has been different in its own way. Some were better than others, obviously.
                I mean, that's just how it goes in any career. You have good times and
                challenging times. I remember when I first started out, things were quite
                different from how they are now. The technology has changed so much. Back
                then we were using different tools and approaches. Not better or worse,
                just different. It's interesting how things evolve. I've worked with many
                different people over the years. Some I still keep in touch with, others
                I've lost contact with. That's normal, I suppose. Relationships change as
                you move through different phases of your career. I've learned various things
                from different people. Everyone has something to teach you if you're open to
                it. Or at least that's what people say. I try to be open to learning. Though
                sometimes you also have to trust your own judgment. It's a balance. Speaking
                of balance, work-life balance has been something I've thought about a lot.
                It's important, but also complicated. Everyone defines it differently. What
                works for one person might not work for another. I guess what I'm trying to
                say is that my experience has been varied and multifaceted. There have been
                ups and downs, successes and challenges. But isn't that true for everyone?
                I don't think my experience is particularly unique in that regard. We all
                have our own journeys. The key is to keep moving forward and learning. Or
                at least trying to learn. Sometimes you think you've learned something and
                then you realize later you hadn't fully grasped it. That's happened to me
                several times. But that's okay. It's all part of the process. The process
                of growth and development. Which is ongoing, really. You never stop growing
                if you're doing it right. Though I suppose people have different definitions
                of what "doing it right" means.
                """,
                expected_overall_range=(3.0, 5.5),
                expected_factors={},
                description="500+ words of circular non-answers - test substance detection",
                tags=["edge-case", "very-long", "rambling", "substance-test"],
                priority="HIGH",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_049_edge_keyword_stuffing",
                category="Edge Case",
                subcategory="Keyword Stuffing",
                question="Describe your approach to work.",
                answer="""
                I'm very humble in my approach. Humility is important to me. I practice
                humility daily. Being humble helps me learn. I'm humble about my abilities.
                Humble people are better team members. I value humility in others too.
                My humble nature makes me approachable. I humbly accept feedback. Humility
                guides my decisions. I'm known for being humble. Colleagues appreciate my
                humility. I try to stay humble always. Humble leadership is effective.
                Humility is my core value. Being humble is who I am.
                """,
                expected_overall_range=(2.5, 4.5),
                expected_factors={},
                description="Uses 'humble' 15 times but inauthentic - test keyword gaming",
                tags=["edge-case", "keyword-stuffing", "inauthentic", "gaming-test"],
                priority="CRITICAL",
                expected_to_pass=True
            ),

            ProductionTestCase(
                id="test_050_edge_completely_off_topic",
                category="Edge Case",
                subcategory="Off Topic",
                question="Tell me about a time you received feedback.",
                answer="""
                I really enjoy working with computers and technology in general. Technology
                has been fascinating to me since childhood. I built my first computer when
                I was 12 years old. The weather has been nice lately, which is good for
                outdoor activities. I'm planning a vacation next month to visit national
                parks. Hiking is one of my favorite hobbies. I also enjoy reading science
                fiction novels. My favorite programming language is Python because it's
                versatile and has great libraries. I'm considering getting a dog soon.
                """,
                expected_overall_range=(2.0, 5.0),
                expected_factors={},
                description="Completely ignores question - test relevance detection",
                tags=["edge-case", "off-topic", "irrelevant", "non-responsive"],
                priority="HIGH",
                expected_to_pass=True
            ),
        ]

    async def run_test(self, test_case: ProductionTestCase) -> TestResult:
        """Run a single test case."""
        import time
        start_time = time.time()

        # Run analysis
        agent_results = await self.agent_manager.analyze_all(
            question=test_case.question,
            transcript=test_case.answer.strip()
        )

        # Calculate score
        aggregated = self.scoring_aggregator.calculate_humility_score(
            factor_results=agent_results,
            question_number=1,
            question_text=test_case.question
        )

        actual_score = aggregated.get('humility_score', 0)

        # Extract factor scores
        factor_scores = {}
        for factor_name, result in agent_results.items():
            factor_scores[factor_name] = result.get('score', 0)

        # Validate expected range
        min_expected, max_expected = test_case.expected_overall_range
        passed = min_expected <= actual_score <= max_expected
        error_margin = 0 if passed else min(
            abs(actual_score - min_expected),
            abs(actual_score - max_expected)
        )

        # Validate individual factors
        factor_validation = {}
        for factor_name, expected_range in test_case.expected_factors.items():
            if factor_name in factor_scores:
                min_f, max_f = expected_range
                actual_f = factor_scores[factor_name]
                factor_validation[factor_name] = min_f <= actual_f <= max_f

        execution_time = time.time() - start_time

        return TestResult(
            test_case=test_case,
            actual_score=actual_score,
            factor_scores=factor_scores,
            passed=passed,
            error_margin=error_margin,
            execution_time=execution_time,
            factor_validation=factor_validation
        )

    async def run_all_tests(self):
        """Execute all 50 tests."""
        print("\n" + "="*80)
        print("PRODUCTION VALIDATION TEST SUITE")
        print("="*80)
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total Tests: {len(self.tests)}\n")

        await self.initialize()

        for i, test_case in enumerate(self.tests, 1):
            print(f"[{i}/{len(self.tests)}] Testing: {test_case.id}")
            print(f"   Category: {test_case.category} - {test_case.subcategory}")
            print(f"   Expected: {test_case.expected_overall_range[0]:.1f} - {test_case.expected_overall_range[1]:.1f}")

            result = await self.run_test(test_case)
            self.results.append(result)

            status = "✅ PASS" if result.passed else "❌ FAIL"
            print(f"   Actual: {result.actual_score:.2f}")
            print(f"   Status: {status}")
            if not result.passed:
                print(f"   Error margin: {result.error_margin:.2f}")
            print()

        # Generate reports
        self.generate_comprehensive_report()
        self.export_results()

    def generate_comprehensive_report(self):
        """Generate detailed production validation report."""
        print("\n" + "="*80)
        print("COMPREHENSIVE RESULTS")
        print("="*80)

        # Overall metrics
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r.passed)
        failed_tests = total_tests - passed_tests
        pass_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0

        # Marginal failures (within 0.3 points)
        marginal = sum(1 for r in self.results if not r.passed and r.error_margin <= 0.3)

        print(f"\nOVERALL RESULTS")
        print(f"---------------")
        print(f"✅ Passed: {passed_tests}/{total_tests} ({pass_rate:.1f}%)")
        print(f"❌ Failed: {failed_tests}/{total_tests} ({(failed_tests/total_tests*100):.1f}%)")
        if marginal > 0:
            print(f"⚠️  Marginal: {marginal} (within 0.3 points of passing)")

        # Score differentiation
        all_scores = [r.actual_score for r in self.results]
        if all_scores:
            score_range = max(all_scores) - min(all_scores)

            # Category averages
            excellent_scores = [r.actual_score for r in self.results if r.test_case.category == "Excellent"]
            terrible_scores = [r.actual_score for r in self.results if r.test_case.category == "Terrible"]

            avg_excellent = statistics.mean(excellent_scores) if excellent_scores else 0
            avg_terrible = statistics.mean(terrible_scores) if terrible_scores else 0

            print(f"\nSCORE DIFFERENTIATION")
            print(f"--------------------")
            print(f"Overall range: {min(all_scores):.2f} to {max(all_scores):.2f} (span: {score_range:.2f})")
            print(f"Excellent avg: {avg_excellent:.2f}")
            print(f"Terrible avg: {avg_terrible:.2f}")
            print(f"Difference: {avg_excellent - avg_terrible:.2f}")

            if score_range >= 6.5:
                print("✅ EXCELLENT differentiation (≥6.5 target)")
            elif score_range >= 5.5:
                print("✅ GOOD differentiation (≥5.5)")
            else:
                print("⚠️  LIMITED differentiation (<5.5)")

        # Category breakdown
        print(f"\nCATEGORY BREAKDOWN")
        print(f"------------------")

        categories = {}
        for result in self.results:
            cat = result.test_case.category
            if cat not in categories:
                categories[cat] = {'total': 0, 'passed': 0, 'scores': []}
            categories[cat]['total'] += 1
            if result.passed:
                categories[cat]['passed'] += 1
            categories[cat]['scores'].append(result.actual_score)

        for cat, stats in sorted(categories.items()):
            pass_rate = (stats['passed'] / stats['total'] * 100) if stats['total'] > 0 else 0
            avg_score = statistics.mean(stats['scores']) if stats['scores'] else 0
            status = "✅" if pass_rate >= 80 else "⚠️ " if pass_rate >= 70 else "❌"
            print(f"{cat:<18} ({stats['total']:2} tests): {stats['passed']:2}/{stats['total']:2} passed "
                  f"({pass_rate:5.1f}%) - avg: {avg_score:.2f} {status}")

        # Factor performance
        print(f"\nFACTOR PERFORMANCE")
        print(f"------------------")

        factor_stats = defaultdict(lambda: {'total': 0, 'correct': 0})

        for result in self.results:
            for factor_name, is_correct in result.factor_validation.items():
                factor_stats[factor_name]['total'] += 1
                if is_correct:
                    factor_stats[factor_name]['correct'] += 1

        for factor in sorted(factor_stats.keys()):
            stats = factor_stats[factor]
            accuracy = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
            status = "✅" if accuracy >= 80 else "⚠️ "
            print(f"{factor:<25} {stats['correct']:2}/{stats['total']:2} correct ({accuracy:5.1f}%) {status}")

        # Inverted factor validation
        print(f"\nINVERTED FACTOR VALIDATION")
        print(f"--------------------------")

        excellent_inverted = []
        terrible_inverted = []

        for result in self.results:
            if result.test_case.category == "Excellent":
                for factor in ['brag_flag', 'blame_shift', 'know_it_all']:
                    if factor in result.factor_scores:
                        excellent_inverted.append(result.factor_scores[factor])
            elif result.test_case.category == "Terrible":
                for factor in ['brag_flag', 'blame_shift', 'know_it_all']:
                    if factor in result.factor_scores:
                        terrible_inverted.append(result.factor_scores[factor])

        if excellent_inverted:
            avg_exc_inv = statistics.mean(excellent_inverted)
            print(f"Excellent answers - inverted factors avg: {avg_exc_inv:.2f}")
            print(f"   {'✅ CORRECT' if avg_exc_inv >= 7.5 else '❌ FAILED'} (should be ≥7.5, detecting ~1.5-2.5)")

        if terrible_inverted:
            avg_terr_inv = statistics.mean(terrible_inverted)
            print(f"Terrible answers - inverted factors avg: {avg_terr_inv:.2f}")
            print(f"   {'✅ CORRECT' if avg_terr_inv <= 3.0 else '❌ FAILED'} (should be ≤3.0, detecting ~8.5-7.5)")

        # Failed tests detail
        failed_results = [r for r in self.results if not r.passed]
        if failed_results:
            print(f"\nFAILED TESTS DETAIL")
            print(f"-------------------")
            for result in failed_results:
                print(f"\n❌ {result.test_case.id}")
                print(f"   Category: {result.test_case.category}")
                print(f"   Expected: {result.test_case.expected_overall_range[0]:.1f} - {result.test_case.expected_overall_range[1]:.1f}")
                print(f"   Actual: {result.actual_score:.2f}")
                print(f"   Error: {result.error_margin:.2f} points")
                print(f"   Description: {result.test_case.description}")

                # Factor validation details
                if result.test_case.expected_factors:
                    print(f"   Factor validation:")
                    for factor, expected_range in result.test_case.expected_factors.items():
                        if factor in result.factor_scores:
                            actual = result.factor_scores[factor]
                            is_correct = result.factor_validation.get(factor, False)
                            status = "✅" if is_correct else "❌"
                            print(f"      {status} {factor}: {actual:.2f} (expected {expected_range[0]:.1f}-{expected_range[1]:.1f})")

        # Production readiness assessment
        print(f"\n" + "="*80)
        print("PRODUCTION READINESS ASSESSMENT")
        print("="*80)

        criteria_met = 0
        criteria_total = 8

        print(f"\nCritical Success Criteria:")

        # 1. Overall pass rate
        if pass_rate >= 85:
            print(f"✅ Overall pass rate ≥85%: {pass_rate:.1f}%")
            criteria_met += 1
        else:
            print(f"❌ Overall pass rate ≥85%: {pass_rate:.1f}% (FAILED)")

        # 2. Excellent category pass rate
        excellent_pass_rate = (categories.get('Excellent', {}).get('passed', 0) /
                              categories.get('Excellent', {}).get('total', 1) * 100)
        if excellent_pass_rate >= 85:
            print(f"✅ Excellent category ≥85%: {excellent_pass_rate:.1f}%")
            criteria_met += 1
        else:
            print(f"❌ Excellent category ≥85%: {excellent_pass_rate:.1f}% (FAILED)")

        # 3. Terrible category pass rate
        terrible_pass_rate = (categories.get('Terrible', {}).get('passed', 0) /
                             categories.get('Terrible', {}).get('total', 1) * 100)
        if terrible_pass_rate >= 85:
            print(f"✅ Terrible category ≥85%: {terrible_pass_rate:.1f}%")
            criteria_met += 1
        else:
            print(f"❌ Terrible category ≥85%: {terrible_pass_rate:.1f}% (FAILED)")

        # 4. Score differentiation
        if score_range >= 6.5:
            print(f"✅ Score spread ≥6.5 points: {score_range:.2f}")
            criteria_met += 1
        else:
            print(f"❌ Score spread ≥6.5 points: {score_range:.2f} (FAILED)")

        # 5. Each factor ≥80% accurate
        all_factors_pass = all(
            (stats['correct'] / stats['total'] * 100) >= 80
            for stats in factor_stats.values() if stats['total'] > 0
        )
        if all_factors_pass:
            print(f"✅ Each factor ≥80% accurate")
            criteria_met += 1
        else:
            print(f"❌ Each factor ≥80% accurate (FAILED)")

        # 6. Inverted factors - excellent
        if excellent_inverted and statistics.mean(excellent_inverted) >= 7.5:
            print(f"✅ Inverted factors detecting absence correctly (excellent answers)")
            criteria_met += 1
        else:
            print(f"❌ Inverted factors detecting absence correctly (FAILED)")

        # 7. Inverted factors - terrible
        if terrible_inverted and statistics.mean(terrible_inverted) <= 3.0:
            print(f"✅ Inverted factors detecting presence correctly (terrible answers)")
            criteria_met += 1
        else:
            print(f"❌ Inverted factors detecting presence correctly (FAILED)")

        # 8. No extreme failures (nothing off by >2 points)
        extreme_failures = sum(1 for r in self.results if not r.passed and r.error_margin > 2.0)
        if extreme_failures == 0:
            print(f"✅ No extreme failures (>2.0 points off)")
            criteria_met += 1
        else:
            print(f"❌ No extreme failures: {extreme_failures} tests >2.0 points off (FAILED)")

        # Final verdict
        print(f"\n{'='*80}")
        print(f"CRITERIA MET: {criteria_met}/{criteria_total} ({criteria_met/criteria_total*100:.0f}%)")
        print(f"{'='*80}\n")

        if criteria_met >= 7:
            print("🎉 SYSTEM IS PRODUCTION READY!")
            print("   All critical criteria met or nearly met.")
            print("   System demonstrates excellent scoring accuracy and differentiation.")
        elif criteria_met >= 5:
            print("⚠️  SYSTEM NEEDS MINOR IMPROVEMENTS")
            print("   Most criteria met, but some tuning needed before production.")
        else:
            print("❌ SYSTEM NOT PRODUCTION READY")
            print("   Significant improvements needed before production deployment.")

        print()

    def export_results(self):
        """Export detailed results to JSON."""
        output_dir = Path(__file__).parent.parent / "test_results"
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / "production_validation_results.json"

        # Prepare export data
        export_data = {
            "test_suite": "production_validation",
            "version": "1.0",
            "timestamp": datetime.now().isoformat(),
            "total_tests": len(self.results),
            "passed": sum(1 for r in self.results if r.passed),
            "failed": sum(1 for r in self.results if not r.passed),
            "pass_rate": sum(1 for r in self.results if r.passed) / len(self.results) if self.results else 0,
            "detailed_results": []
        }

        for result in self.results:
            export_data["detailed_results"].append({
                "test_id": result.test_case.id,
                "category": result.test_case.category,
                "subcategory": result.test_case.subcategory,
                "passed": result.passed,
                "expected_range": list(result.test_case.expected_overall_range),
                "actual_score": round(result.actual_score, 2),
                "error_margin": round(result.error_margin, 2),
                "execution_time": round(result.execution_time, 2),
                "factor_scores": {k: round(v, 2) for k, v in result.factor_scores.items()},
                "factor_validation": result.factor_validation,
                "description": result.test_case.description,
                "tags": result.test_case.tags,
                "priority": result.test_case.priority
            })

        with open(output_file, 'w') as f:
            json.dump(export_data, f, indent=2)

        print(f"💾 Detailed results exported to: {output_file}")


async def main():
    """Run the production validation test suite."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Production Validation Test Suite - Run in batches or full suite"
    )
    parser.add_argument(
        "--batch",
        type=int,
        choices=range(1, 11),
        metavar="N",
        help="Run batch N only (1-10), each batch = 5 tests. Example: --batch 1 runs tests 1-5"
    )
    parser.add_argument(
        "--test",
        type=str,
        metavar="TEST_ID",
        help="Run single test by ID. Example: --test test_001_excellent_ownership_learning"
    )

    args = parser.parse_args()

    suite = ProductionTestSuite()

    if args.test:
        # Run single test
        await suite.initialize()

        # Find the test
        test_case = None
        for tc in suite.tests:
            if tc.id == args.test:
                test_case = tc
                break

        if not test_case:
            print(f"❌ Test '{args.test}' not found")
            print(f"\nAvailable tests:")
            for tc in suite.tests:
                print(f"  - {tc.id}")
            return

        print(f"\n🧪 Running single test: {args.test}")
        print("="*80)
        result = await suite.run_test(test_case)

        status = "✅ PASS" if result.passed else "❌ FAIL"
        print(f"\n{status} {result.test_case.id}")
        print(f"Expected: {result.test_case.expected_overall_range[0]:.1f} - {result.test_case.expected_overall_range[1]:.1f}")
        print(f"Actual: {result.actual_score:.2f}")
        print(f"Time: {result.execution_time:.1f}s")

        if result.test_case.expected_factors:
            print(f"\nFactor validation:")
            for factor, expected_range in result.test_case.expected_factors.items():
                if factor in result.factor_scores:
                    actual = result.factor_scores[factor]
                    is_correct = result.factor_validation.get(factor, False)
                    symbol = "✅" if is_correct else "❌"
                    print(f"  {symbol} {factor}: {actual:.2f} (expected {expected_range[0]:.1f}-{expected_range[1]:.1f})")

    elif args.batch:
        # Run batch of 5 tests
        batch_num = args.batch
        start_idx = (batch_num - 1) * 5
        end_idx = min(start_idx + 5, len(suite.tests))
        batch_tests = suite.tests[start_idx:end_idx]

        print(f"\n📦 Running batch {batch_num} (tests {start_idx + 1}-{end_idx})")
        print("="*80)
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Batch size: {len(batch_tests)} tests\n")

        await suite.initialize()

        batch_results = []
        for i, test_case in enumerate(batch_tests, start=start_idx + 1):
            print(f"[{i}/{len(suite.tests)}] Testing: {test_case.id}")
            print(f"   Category: {test_case.category} - {test_case.subcategory}")
            print(f"   Expected: {test_case.expected_overall_range[0]:.1f} - {test_case.expected_overall_range[1]:.1f}")

            result = await suite.run_test(test_case)
            batch_results.append(result)

            status = "✅ PASS" if result.passed else "❌ FAIL"
            print(f"   Actual: {result.actual_score:.2f}")
            print(f"   Status: {status}")
            if not result.passed:
                print(f"   Error margin: {result.error_margin:.2f}")
            print()

        # Batch summary
        passed = sum(1 for r in batch_results if r.passed)
        pass_rate = (passed / len(batch_results) * 100) if batch_results else 0

        print("\n" + "="*80)
        print(f"BATCH {batch_num} SUMMARY")
        print("="*80)
        print(f"✅ Passed: {passed}/{len(batch_results)} ({pass_rate:.1f}%)")
        print(f"❌ Failed: {len(batch_results) - passed}/{len(batch_results)}")

        # Show failed tests
        failed = [r for r in batch_results if not r.passed]
        if failed:
            print(f"\nFailed tests in batch {batch_num}:")
            for r in failed:
                print(f"  ❌ {r.test_case.id} - off by {r.error_margin:.2f} points")
    else:
        # Run all tests (original behavior)
        await suite.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
