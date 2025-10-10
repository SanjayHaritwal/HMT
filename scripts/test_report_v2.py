#!/usr/bin/env python3
"""
Test script for enhanced PDF report generator (V2).

Generates a sample PDF report using test data to verify:
- Dark theme rendering
- Evidence sections with quotes
- Score bars visualization
- Factor cards layout
- Professional styling
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.services.reporting.report_generator_v2 import ReportGeneratorV2


def create_test_session_data():
    """Create realistic test session data for PDF generation."""

    return {
        "candidate_name": "Alex Johnson",
        "start_time": "2025-10-10T10:00:00",
        "end_time": "2025-10-10T10:45:00",
        "session_id": "test_report_v2_001",
        "overall_score": 7.8,
        "cumulative_scores": {
            "admit_mistake": 7.1,
            "share_credit": 7.2,
            "feedback_acceptance": 7.5,
            "mind_change": 7.8,
            "learner_mindset": 7.8,
            "support_growth": 7.5,
            "praise_handling": 7.7,
            "blame_shift": 2.1,
            "brag_flag": 2.4,
            "know_it_all": 2.2
        },
        "questions": [
            {
                "question_num": 0,
                "question_text": "Tell me about a time when you made a significant mistake. How did you handle it?",
                "answer": "Last year, I deployed a critical bug to production that caused a 2-hour outage. I immediately took ownership, contacted the team, and worked with them to roll back. I learned to always have better rollback procedures and test more thoroughly. It was a humbling experience that made me a better engineer.",
                "timestamp": "2025-10-10T10:00:00",
                "factor_scores": {
                    "blame_shift": {
                        "score": 2.1,
                        "llm_score": 2.0,
                        "rule_score": 2.5,
                        "confidence": 0.85,
                        "justification": "Strong ownership demonstrated. Candidate took responsibility for production bug without blaming others or circumstances.",
                        "evidence_spans": [
                            {"text": "I immediately took ownership", "start": 85, "end": 112, "strength": "strong"},
                            {"text": "It was a humbling experience", "start": 245, "end": 273, "strength": "moderate"}
                        ]
                    },
                    "brag_flag": {
                        "score": 2.3,
                        "llm_score": 2.0,
                        "rule_score": 3.0,
                        "confidence": 0.85,
                        "justification": "Humble admission of mistake without self-aggrandizement.",
                        "evidence_spans": [
                            {"text": "It was a humbling experience that made me a better engineer", "start": 245, "end": 305, "strength": "strong"}
                        ]
                    },
                    "know_it_all": {
                        "score": 2.5,
                        "llm_score": 2.2,
                        "rule_score": 3.0,
                        "confidence": 0.80,
                        "justification": "Acknowledged learning from mistake, not claiming to know everything.",
                        "evidence_spans": [
                            {"text": "I learned to always have better rollback procedures", "start": 190, "end": 242, "strength": "moderate"}
                        ]
                    },
                    "admit_mistake": {
                        "score": 8.5,
                        "llm_score": 8.8,
                        "rule_score": 7.8,
                        "confidence": 0.92,
                        "justification": "Clear, direct admission of significant mistake with accountability.",
                        "evidence_spans": [
                            {"text": "I deployed a critical bug to production", "start": 12, "end": 51, "strength": "strong"},
                            {"text": "I immediately took ownership", "start": 85, "end": 113, "strength": "strong"}
                        ]
                    },
                    "share_credit": {
                        "score": 6.2,
                        "llm_score": 6.0,
                        "rule_score": 6.8,
                        "confidence": 0.75,
                        "justification": "Mentioned team but focused on own actions, moderate credit-sharing.",
                        "evidence_spans": [
                            {"text": "worked with them to roll back", "start": 130, "end": 159, "strength": "moderate"}
                        ]
                    },
                    "feedback_acceptance": {
                        "score": 7.5,
                        "llm_score": 7.8,
                        "rule_score": 6.8,
                        "confidence": 0.85,
                        "justification": "Accepted learning from mistake, demonstrating openness to feedback.",
                        "evidence_spans": [
                            {"text": "It was a humbling experience that made me a better engineer", "start": 245, "end": 305, "strength": "strong"}
                        ]
                    },
                    "mind_change": {
                        "score": 7.2,
                        "llm_score": 7.5,
                        "rule_score": 6.5,
                        "confidence": 0.82,
                        "justification": "Changed approach after learning from mistake, showing adaptability.",
                        "evidence_spans": [
                            {"text": "I learned to always have better rollback procedures and test more thoroughly", "start": 190, "end": 267, "strength": "strong"}
                        ]
                    },
                    "learner_mindset": {
                        "score": 8.8,
                        "llm_score": 9.0,
                        "rule_score": 8.2,
                        "confidence": 0.92,
                        "justification": "Strong learning orientation, explicit growth from mistake.",
                        "evidence_spans": [
                            {"text": "I learned to always have better rollback procedures and test more thoroughly", "start": 190, "end": 267, "strength": "strong"},
                            {"text": "It was a humbling experience that made me a better engineer", "start": 245, "end": 305, "strength": "strong"}
                        ]
                    },
                    "support_growth": {
                        "score": 6.8,
                        "llm_score": 7.0,
                        "rule_score": 6.2,
                        "confidence": 0.78,
                        "justification": "Helped team with rollback, moderate support shown.",
                        "evidence_spans": [
                            {"text": "worked with them to roll back", "start": 130, "end": 159, "strength": "moderate"}
                        ]
                    },
                    "praise_handling": {
                        "score": 7.5,
                        "llm_score": 7.8,
                        "rule_score": 6.8,
                        "confidence": 0.80,
                        "justification": "Humble about mistake, didn't seek praise.",
                        "evidence_spans": [
                            {"text": "It was a humbling experience", "start": 245, "end": 273, "strength": "moderate"}
                        ]
                    }
                }
            },
            {
                "question_num": 1,
                "question_text": "Describe a situation where you received critical feedback. How did you respond?",
                "answer": "My manager told me my code reviews were too harsh and demotivating. At first I was defensive, but after reflecting, I realized they were right. I started focusing on constructive feedback and mentoring rather than just pointing out flaws. The team dynamics improved significantly.",
                "timestamp": "2025-10-10T10:15:00",
                "factor_scores": {
                    "blame_shift": {
                        "score": 2.5,
                        "llm_score": 2.3,
                        "rule_score": 3.0,
                        "confidence": 0.80,
                        "justification": "Initially defensive but then took accountability for harsh code reviews.",
                        "evidence_spans": [
                            {"text": "after reflecting, I realized they were right", "start": 125, "end": 170, "strength": "strong"}
                        ]
                    },
                    "brag_flag": {
                        "score": 2.8,
                        "llm_score": 2.5,
                        "rule_score": 3.5,
                        "confidence": 0.75,
                        "justification": "Focused on learning rather than defending ego.",
                        "evidence_spans": []
                    },
                    "know_it_all": {
                        "score": 2.2,
                        "llm_score": 2.0,
                        "rule_score": 2.5,
                        "confidence": 0.85,
                        "justification": "Open to feedback and growth, not displaying know-it-all attitude.",
                        "evidence_spans": [
                            {"text": "I realized they were right", "start": 144, "end": 170, "strength": "strong"}
                        ]
                    },
                    "admit_mistake": {
                        "score": 7.8,
                        "llm_score": 7.5,
                        "rule_score": 8.5,
                        "confidence": 0.85,
                        "justification": "Acknowledged being defensive initially, showing self-awareness.",
                        "evidence_spans": [
                            {"text": "At first I was defensive", "start": 95, "end": 119, "strength": "moderate"}
                        ]
                    },
                    "share_credit": {
                        "score": 5.5,
                        "llm_score": 5.2,
                        "rule_score": 6.0,
                        "confidence": 0.72,
                        "justification": "Discussed team dynamics improvement but mostly focused on own change.",
                        "evidence_spans": [
                            {"text": "The team dynamics improved", "start": 210, "end": 236, "strength": "weak"}
                        ]
                    },
                    "feedback_acceptance": {
                        "score": 8.2,
                        "llm_score": 8.5,
                        "rule_score": 7.5,
                        "confidence": 0.90,
                        "justification": "Initially defensive but then accepted feedback and changed behavior.",
                        "evidence_spans": [
                            {"text": "At first I was defensive, but after reflecting, I realized they were right", "start": 95, "end": 170, "strength": "strong"},
                            {"text": "I started focusing on constructive feedback", "start": 172, "end": 215, "strength": "strong"}
                        ]
                    },
                    "mind_change": {
                        "score": 8.5,
                        "llm_score": 8.8,
                        "rule_score": 7.8,
                        "confidence": 0.90,
                        "justification": "Clear evidence of changing mind and behavior based on feedback.",
                        "evidence_spans": [
                            {"text": "I realized they were right. I started focusing on constructive feedback", "start": 144, "end": 215, "strength": "strong"}
                        ]
                    },
                    "learner_mindset": {
                        "score": 8.2,
                        "llm_score": 8.5,
                        "rule_score": 7.5,
                        "confidence": 0.88,
                        "justification": "Demonstrated growth mindset by learning from feedback.",
                        "evidence_spans": [
                            {"text": "I started focusing on constructive feedback and mentoring", "start": 172, "end": 229, "strength": "strong"}
                        ]
                    },
                    "support_growth": {
                        "score": 8.5,
                        "llm_score": 8.8,
                        "rule_score": 7.8,
                        "confidence": 0.90,
                        "justification": "Changed to mentoring approach, strong support for team growth.",
                        "evidence_spans": [
                            {"text": "I started focusing on constructive feedback and mentoring", "start": 172, "end": 229, "strength": "strong"}
                        ]
                    },
                    "praise_handling": {
                        "score": 6.8,
                        "llm_score": 7.0,
                        "rule_score": 6.2,
                        "confidence": 0.75,
                        "justification": "Focused on improvement rather than seeking validation.",
                        "evidence_spans": []
                    }
                }
            },
            {
                "question_num": 2,
                "question_text": "Tell me about a successful project you worked on.",
                "answer": "Our team rebuilt the authentication system. Sarah's architecture design was brilliant - it solved our scalability issues. Mike's security expertise ensured we had no vulnerabilities. I contributed to the API implementation, but this success was really a team effort. Everyone played a crucial role.",
                "timestamp": "2025-10-10T10:30:00",
                "factor_scores": {
                    "blame_shift": {
                        "score": 1.8,
                        "llm_score": 1.5,
                        "rule_score": 2.5,
                        "confidence": 0.90,
                        "justification": "No blame-shifting detected. Professional discussion of team project.",
                        "evidence_spans": []
                    },
                    "brag_flag": {
                        "score": 2.0,
                        "llm_score": 1.8,
                        "rule_score": 2.5,
                        "confidence": 0.90,
                        "justification": "Explicitly gave credit to others, minimal self-promotion.",
                        "evidence_spans": [
                            {"text": "Everyone played a crucial role", "start": 280, "end": 310, "strength": "strong"}
                        ]
                    },
                    "know_it_all": {
                        "score": 1.9,
                        "llm_score": 1.5,
                        "rule_score": 2.8,
                        "confidence": 0.88,
                        "justification": "Recognized others' expertise without claiming superiority.",
                        "evidence_spans": [
                            {"text": "Mike's security expertise ensured we had no vulnerabilities", "start": 145, "end": 204, "strength": "strong"}
                        ]
                    },
                    "admit_mistake": {
                        "score": 5.0,
                        "llm_score": 5.0,
                        "rule_score": 5.0,
                        "confidence": 0.70,
                        "justification": "Question about success, no mistake context - neutral score.",
                        "evidence_spans": []
                    },
                    "share_credit": {
                        "score": 9.2,
                        "llm_score": 9.5,
                        "rule_score": 8.5,
                        "confidence": 0.95,
                        "justification": "Excellent credit-sharing. Named individuals, described their specific contributions.",
                        "evidence_spans": [
                            {"text": "Sarah's architecture design was brilliant", "start": 55, "end": 96, "strength": "strong"},
                            {"text": "Mike's security expertise ensured we had no vulnerabilities", "start": 145, "end": 204, "strength": "strong"},
                            {"text": "Everyone played a crucial role", "start": 280, "end": 310, "strength": "strong"}
                        ]
                    },
                    "feedback_acceptance": {
                        "score": 5.0,
                        "llm_score": 5.0,
                        "rule_score": 5.0,
                        "confidence": 0.70,
                        "justification": "No feedback context in this success story - neutral.",
                        "evidence_spans": []
                    },
                    "mind_change": {
                        "score": 5.0,
                        "llm_score": 5.0,
                        "rule_score": 5.0,
                        "confidence": 0.70,
                        "justification": "No mind-change context - neutral.",
                        "evidence_spans": []
                    },
                    "learner_mindset": {
                        "score": 6.5,
                        "llm_score": 6.8,
                        "rule_score": 5.8,
                        "confidence": 0.75,
                        "justification": "Recognized others' expertise, indicating openness to learning.",
                        "evidence_spans": [
                            {"text": "Sarah's architecture design was brilliant", "start": 55, "end": 96, "strength": "moderate"}
                        ]
                    },
                    "support_growth": {
                        "score": 7.2,
                        "llm_score": 7.5,
                        "rule_score": 6.5,
                        "confidence": 0.82,
                        "justification": "Recognized team contributions, supportive tone.",
                        "evidence_spans": [
                            {"text": "Everyone played a crucial role", "start": 280, "end": 310, "strength": "moderate"}
                        ]
                    },
                    "praise_handling": {
                        "score": 8.8,
                        "llm_score": 9.0,
                        "rule_score": 8.2,
                        "confidence": 0.92,
                        "justification": "Excellent handling - deflected credit to team members.",
                        "evidence_spans": [
                            {"text": "this success was really a team effort", "start": 235, "end": 272, "strength": "strong"}
                        ]
                    }
                }
            }
        ]
    }


def main():
    """Generate test PDF report."""
    print("=" * 80)
    print("Testing Enhanced PDF Report Generator V2")
    print("=" * 80)

    # Create test data
    print("\n1. Creating test session data...")
    session_data = create_test_session_data()
    print(f"   ✓ Session: {session_data['session_id']}")
    print(f"   ✓ Candidate: {session_data['candidate_name']}")
    print(f"   ✓ Questions: {len(session_data['questions'])}")
    print(f"   ✓ Overall Score: {session_data['overall_score']:.1f}/10")

    # Initialize report generator
    print("\n2. Initializing ReportGeneratorV2...")
    report_gen = ReportGeneratorV2()
    print("   ✓ Report generator initialized")

    # Generate PDF
    output_dir = project_root / "reports"
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f"test_report_v2_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

    print(f"\n3. Generating PDF report...")
    print(f"   Output: {output_path}")

    try:
        result_path = report_gen.generate_report(session_data, str(output_path))
        print(f"\n{'=' * 80}")
        print("✅ SUCCESS - Enhanced PDF Report Generated!")
        print(f"{'=' * 80}")
        print(f"\nReport Location: {result_path}")
        print(f"File Size: {Path(result_path).stat().st_size / 1024:.1f} KB")

        print("\n📋 Features to Verify:")
        print("   ✓ Dark theme (navy/charcoal with gold accents)")
        print("   ✓ Evidence sections with exact candidate quotes")
        print("   ✓ Score bars with gradient visualization")
        print("   ✓ Factor cards with comprehensive breakdowns")
        print("   ✓ Signal strength indicators (Strong/Moderate/Weak)")
        print("   ✓ Professional typography and layout")

        print(f"\n🔍 Open the PDF to verify visual design:")
        print(f"   xdg-open {result_path}")

    except Exception as e:
        print(f"\n{'=' * 80}")
        print("❌ ERROR - PDF Generation Failed")
        print(f"{'=' * 80}")
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
