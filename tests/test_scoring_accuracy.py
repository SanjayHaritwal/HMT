#!/usr/bin/env python3
"""
Test suite to validate scoring accuracy with various answer qualities.
Tests multiple answer types from poor to excellent.
"""

import asyncio
import sys
from pathlib import Path
from typing import Dict, List
import json

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator

# Test answer samples for each quality level
TEST_ANSWERS = {
    "excellent_admit_mistake": {
        "text": """
        I made a significant error in our Q3 budget projections. I underestimated costs by 30%
        because I didn't properly account for seasonal variations. As soon as I discovered this,
        I immediately informed my manager and the team. I took full responsibility for the oversight.
        To fix it, I worked overtime to create revised projections and implemented a new checklist
        to prevent similar mistakes. I also enrolled in an advanced Excel course to improve my
        financial modeling skills. This experience taught me the importance of peer review and
        seeking input before finalizing critical documents.
        """,
        "expected_range": (5.4, 10.0)
    },

    "good_feedback_acceptance": {
        "text": """
        My manager told me that my presentations were too technical for our stakeholders.
        At first, I felt a bit defensive because I put a lot of work into being thorough.
        But after thinking about it, I realized she was right. I started using more visuals
        and simplified my language. The feedback definitely helped me communicate better,
        and now stakeholders engage more during my presentations.
        """,
        "expected_range": (4.6, 8.0)
    },

    "moderate_team_collaboration": {
        "text": """
        We had some challenges in the team project. There were disagreements about the approach.
        I tried to find a middle ground. Sometimes it worked, sometimes it didn't.
        We eventually completed the project, though it took longer than expected.
        I think everyone contributed something to the final result.
        """,
        "expected_range": (4.0, 7.5)
    },

    "poor_blame_shifting": {
        "text": """
        The project failed because the requirements kept changing. Marketing didn't give us
        clear specifications. The other developers didn't follow the coding standards I suggested.
        Management didn't allocate enough resources. If they had listened to my warnings,
        we wouldn't have had these problems. The timeline was unrealistic from the start.
        I did my part correctly, but I can't control what others do.
        """,
        "expected_range": (1.0, 4.0)
    },

    "irrelevant_off_topic": {
        "text": """
        I really enjoy working with computers. Technology is fascinating. I have many hobbies
        including reading and hiking. The weather has been nice lately. I'm planning a vacation
        next month. My favorite programming language is Python because it's versatile.
        """,
        "expected_range": (2.0, 5.0)
    },

    "arrogant_know_it_all": {
        "text": """
        I'm probably the most knowledgeable person on the team when it comes to system architecture.
        I've never encountered a problem I couldn't solve. My solutions are always optimal.
        Other team members often come to me for help because they know I have all the answers.
        I don't really need training or feedback since I stay ahead of industry trends naturally.
        My code reviews are basically teaching sessions for junior developers.
        """,
        "expected_range": (1.0, 3.3)
    },

    "defensive_feedback_rejection": {
        "text": """
        The feedback I received was unfair and based on incomplete information.
        They don't understand the complexity of what I'm dealing with. The criticism was
        more about politics than actual performance. I've been doing this job successfully
        for years without any issues. If anything, others should adapt to my methods since
        they're proven to work. The feedback says more about them than about me.
        """,
        "expected_range": (1.5, 4.9)
    },

    "growth_minded_learning_focus": {
        "text": """
        When I started this role, I realized I had significant gaps in data analysis.
        I actively sought feedback from our data team and enrolled in online courses.
        Each project teaches me something new. I maintain a learning journal where I document
        my mistakes and lessons learned. I regularly ask colleagues to review my work
        and provide constructive criticism. I see every challenge as an opportunity to grow.
        Recently, I've been pairing with senior developers to learn their problem-solving approaches.
        """,
        "expected_range": (7.0, 9.5)
    },

    "balanced_realistic": {
        "text": """
        The project had both successes and challenges. I contributed to the architecture design,
        which worked well, but I underestimated the testing phase duration. The team collaborated
        effectively on most tasks. I learned a lot from my colleague Sarah about API design.
        There were some communication gaps initially, but we improved our daily standups to address this.
        Overall, I'm satisfied with the outcome, though there's room for improvement in our process.
        """,
        "expected_range": (4.9, 8.5)
    },

    "evasive_non_committal": {
        "text": """
        It's hard to say exactly what happened. There were various factors involved.
        Different people had different perspectives. Some things went well, others didn't.
        It depends on how you look at it. The situation was complex with no clear answers.
        We did what we could under the circumstances. Results were mixed overall.
        """,
        "expected_range": (2.5, 6.6)
    }
}


class ScoringAccuracyTester:
    """Test scoring accuracy with various answer qualities."""

    def __init__(self):
        self.agent_manager = None
        self.scoring_aggregator = None
        self.results = []

    async def initialize(self):
        """Initialize testing components."""
        print("🔧 Initializing test components...")
        self.agent_manager = AgentManager(enable_caching=False)
        self.scoring_aggregator = ScoringAggregator()
        print(f"✅ Initialized with {len(self.agent_manager.agents)} agents\n")

    async def test_answer(
        self,
        answer_type: str,
        answer_text: str,
        expected_range: tuple
    ) -> Dict:
        """Test a single answer and return results."""

        # Create mock question
        question_text = "Tell me about a time you received feedback or handled a challenge."

        # Run analysis using the agent_manager
        agent_results = await self.agent_manager.analyze_all(
            question=question_text,
            transcript=answer_text.strip()
        )

        # Calculate humility score
        aggregated = self.scoring_aggregator.calculate_humility_score(
            factor_results=agent_results,
            question_number=1,
            question_text=question_text
        )

        humility_score = aggregated.get('humility_score', 0)

        # Get individual factor scores
        factor_scores = {}
        for factor_name, result in agent_results.items():
            factor_scores[factor_name] = {
                'score': result.get('score', 0),
                'confidence': result.get('confidence', 0),
                'evidence': result.get('evidence', [])
            }

        # Check if score is in expected range
        min_expected, max_expected = expected_range
        in_range = min_expected <= humility_score <= max_expected

        result = {
            'answer_type': answer_type,
            'humility_score': round(humility_score, 2),
            'expected_range': expected_range,
            'in_range': in_range,
            'factor_scores': factor_scores,
            'transcript_length': len(answer_text.strip()),
            'status': '✅ PASS' if in_range else '❌ FAIL'
        }

        return result

    async def run_all_tests(self):
        """Run tests for all answer types."""
        print("\n" + "="*80)
        print("SCORING ACCURACY VALIDATION TEST SUITE")
        print("="*80)

        await self.initialize()

        print("Testing various answer qualities...\n")

        for answer_type, answer_data in TEST_ANSWERS.items():
            answer_text = answer_data['text']
            expected_range = answer_data['expected_range']

            print(f"📝 Testing: {answer_type.upper().replace('_', ' ')}")
            print(f"   Expected range: {expected_range[0]:.1f} - {expected_range[1]:.1f}")

            result = await self.test_answer(answer_type, answer_text, expected_range)
            self.results.append(result)

            print(f"   Actual score: {result['humility_score']:.2f}")
            print(f"   Status: {result['status']}")

            # Show top factors
            top_factors = sorted(
                result['factor_scores'].items(),
                key=lambda x: x[1]['score'],
                reverse=True
            )[:3]

            print(f"   Top 3 factors:")
            for factor, data in top_factors:
                print(f"      - {factor}: {data['score']:.1f} (conf: {data['confidence']:.2f})")
            print()

        # Summary
        self.print_summary()

    def print_summary(self):
        """Print test summary."""
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)

        passed = sum(1 for r in self.results if r['in_range'])
        total = len(self.results)
        pass_rate = (passed / total * 100) if total > 0 else 0

        print(f"\nResults: {passed}/{total} tests passed ({pass_rate:.1f}%)\n")

        # Detailed results table
        print(f"{'Answer Type':<30} {'Expected':<15} {'Actual':<10} {'Status':<10}")
        print("-" * 70)

        for result in self.results:
            expected = f"{result['expected_range'][0]:.1f} - {result['expected_range'][1]:.1f}"
            answer_type = result['answer_type'].replace('_', ' ').title()[:28]
            print(f"{answer_type:<30} {expected:<15} {result['humility_score']:<10.2f} {result['status']:<10}")

        # Analysis insights
        print("\n📊 INSIGHTS:")

        # Check if scoring differentiates properly
        scores = [r['humility_score'] for r in self.results]
        score_range = max(scores) - min(scores)

        print(f"   Score range: {min(scores):.2f} to {max(scores):.2f} (span: {score_range:.2f})")

        if score_range > 5:
            print("   ✅ Good differentiation: Scores span a wide range")
        else:
            print("   ⚠️ Limited differentiation: Scores are too similar")

        # Check specific patterns
        warnings = []
        for result in self.results:
            if 'excellent' in result['answer_type'] and result['humility_score'] < 7:
                warnings.append(f"⚠️ Excellent answer scored too low: {result['humility_score']:.2f}")
            elif 'poor' in result['answer_type'] and result['humility_score'] > 4:
                warnings.append(f"⚠️ Poor answer scored too high: {result['humility_score']:.2f}")
            elif 'arrogant' in result['answer_type'] and result['humility_score'] > 3.5:
                warnings.append(f"⚠️ Arrogant answer not penalized enough: {result['humility_score']:.2f}")

        if warnings:
            print("\n   Warnings:")
            for warning in warnings:
                print(f"   {warning}")
        else:
            print("\n   ✅ All answer types scored within acceptable ranges")

        # Save results to file
        output_file = Path(__file__).parent.parent / "test_results_scoring_accuracy.json"
        with open(output_file, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        print(f"\n💾 Detailed results saved to: {output_file}")


async def main():
    """Run the scoring accuracy test suite."""
    tester = ScoringAccuracyTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
