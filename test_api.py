# #!/usr/bin/env python3
# """
# Test the FastAPI Interview Assessment API.

# Tests all endpoints to ensure proper functionality.
# """

# import requests
# import json
# from pathlib import Path

# BASE_URL = "http://localhost:8000/api"

# def test_api():
#     """Run comprehensive API tests."""
#     print("🧪 Testing Interview Assessment API")
#     print("=" * 60)

#     # Test 1: Health check
#     print("\n1️⃣  Testing health endpoint...")
#     response = requests.get(f"{BASE_URL}/health")
#     assert response.status_code == 200
#     health = response.json()
#     print(f"✅ Health: {health['status']}")
#     print(f"   Services: {list(health['services'].keys())}")

#     # Test 2: Start session
#     print("\n2️⃣  Testing session start...")
#     response = requests.post(
#         f"{BASE_URL}/sessions/start",
#         json={"candidate_name": "Test Candidate"}
#     )
#     assert response.status_code == 200
#     data = response.json()
#     session_id = data["session_id"]
#     print(f"✅ Session created: {session_id}")
#     print(f"   First question: {data['first_question']['question_text'][:50]}...")

#     # Test 3: Get question
#     print("\n3️⃣  Testing get question...")
#     response = requests.get(f"{BASE_URL}/sessions/{session_id}/question/0")
#     assert response.status_code == 200
#     question = response.json()
#     print(f"✅ Question retrieved: Q{question['question_num'] + 1}")
#     print(f"   Text: {question['question_text'][:60]}...")

#     # Test 4: Get progress
#     print("\n4️⃣  Testing progress endpoint...")
#     response = requests.get(f"{BASE_URL}/sessions/{session_id}/progress")
#     assert response.status_code == 200
#     progress = response.json()
#     print(f"✅ Progress: Q{progress['current_question_num']} / {progress['total_questions']}")
#     print(f"   Status: {progress['status']}")

#     # Test 5: Analyze (with mock transcript)
#     print("\n5️⃣  Testing analysis endpoint...")
#     response = requests.post(
#         f"{BASE_URL}/sessions/{session_id}/analyze",
#         json={
#             "transcript_text": "I made a mistake when I deployed without testing. It was my fault entirely.",
#             "question_num": 0
#         }
#     )
#     assert response.status_code == 200
#     analysis = response.json()
#     print(f"✅ Analysis complete")
#     print(f"   Factors scored: {len(analysis['factor_scores'])}")
#     print(f"   Evidence items: {len(analysis['evidence'])}")
#     if analysis['cumulative_scores']:
#         first_factor = list(analysis['cumulative_scores'].keys())[0]
#         print(f"   Sample score ({first_factor}): {analysis['cumulative_scores'][first_factor]['average_score']:.2f}")

#     # Test 6: Progress after analysis
#     print("\n6️⃣  Testing progress after analysis...")
#     response = requests.get(f"{BASE_URL}/sessions/{session_id}/progress")
#     assert response.status_code == 200
#     progress = response.json()
#     print(f"✅ Cumulative scores: {len(progress['cumulative_scores'])} factors")

#     # Test 7: PDF Report
#     print("\n7️⃣  Testing PDF report generation...")
#     response = requests.get(f"{BASE_URL}/sessions/{session_id}/report/pdf")
#     if response.status_code == 200:
#         print(f"✅ PDF generated: {len(response.content)} bytes")
#         # Save for inspection
#         with open("/tmp/test_report.pdf", "wb") as f:
#             f.write(response.content)
#         print(f"   Saved to: /tmp/test_report.pdf")
#     else:
#         print(f"⚠️  PDF generation returned: {response.status_code}")

#     # Test 8: HTML Report
#     print("\n8️⃣  Testing HTML report generation...")
#     response = requests.get(f"{BASE_URL}/sessions/{session_id}/report/html")
#     if response.status_code == 200:
#         print(f"✅ HTML generated: {len(response.content)} bytes")
#     else:
#         print(f"⚠️  HTML generation returned: {response.status_code}")

#     print("\n" + "=" * 60)
#     print("🎉 All API tests passed!")
#     print("=" * 60)

# if __name__ == "__main__":
#     try:
#         test_api()
#     except requests.exceptions.ConnectionError:
#         print("❌ Error: Cannot connect to API")
#         print("   Make sure the API server is running:")
#         print("   python backend/api/main.py")
#     except AssertionError as e:
#         print(f"❌ Test failed: {e}")
#     except Exception as e:
#         print(f"❌ Unexpected error: {e}")
#         import traceback
#         traceback.print_exc()














"""Enhanced dark theme PDF report generator for humility interviews."""

import logging
from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from math import cos, sin, radians
import re
import html

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    Flowable,
)
from reportlab.lib.colors import HexColor, Color
from reportlab.graphics.shapes import Drawing, Wedge, Line, String, Circle, Polygon
from reportlab.graphics.charts.barcharts import HorizontalBarChart


logger = logging.getLogger(__name__)


class ScoreBar(Flowable):
    """Simple horizontal bar to display a score on a 10-point scale."""

    def __init__(self, score: float, width: float = 4.5 * inch, height: float = 0.25 * inch, max_score: float = 10.0):
        super().__init__()
        self.score = max(0.0, min(max_score, score))
        self.width = width
        self.height = height
        self.max_score = max_score

    def draw(self) -> None:
        fill_ratio = self.score / self.max_score if self.max_score else 0
        fill_width = fill_ratio * self.width

        colors = ReportGeneratorV2.COLORS

        self.canv.setFillColor(colors['bg_panel_alt'])
        self.canv.roundRect(0, 0, self.width, self.height, 3, stroke=0, fill=1)

        if fill_width > 0:
            if self.score >= 8.0:
                fill_color = colors['score_high']
            elif self.score >= 5.0:
                fill_color = colors['score_medium']
            else:
                fill_color = colors['score_low']
            self.canv.setFillColor(fill_color)
            self.canv.roundRect(0, 0, fill_width, self.height, 3, stroke=0, fill=1)

        self.canv.setStrokeColor(colors['border'])
        self.canv.roundRect(0, 0, self.width, self.height, 3, stroke=1, fill=0)

        self.canv.setFillColor(colors['text_secondary'])
        self.canv.setFont('Helvetica-Bold', 10)
        self.canv.drawRightString(self.width + 34, self.height / 4, f"{self.score:.1f}/10")


class ReportGeneratorV2:
    """Dark themed PDF report generator with evidence tables and visuals."""

    COLORS = {
        'bg_dark': HexColor('#1a1d29'),
        'bg_section': HexColor('#2d3142'),
        'bg_panel': HexColor('#3a3d4e'),
        'bg_panel_alt': HexColor('#1f2937'),
        'header': HexColor('#fbbf24'),
        'accent': HexColor('#3b82f6'),
        'accent_alt': HexColor('#10b981'),
        'text_primary': HexColor('#ffffff'),
        'text_secondary': HexColor('#e8e9ed'),
        'text_muted': HexColor('#9ca3af'),
        'text_dim': HexColor('#6b7280'),
        'score_high': HexColor('#22c55e'),
        'score_medium': HexColor('#eab308'),
        'score_low': HexColor('#ef4444'),
        'table_header': HexColor('#374151'),
        'table_row_alt': HexColor('#1f2937'),
        'border': HexColor('#4b5563'),
        'border_light': HexColor('#6b7280'),
        'quote_bg': HexColor('#111827'),
        'quote_border': HexColor('#3b82f6'),
        'timeline': HexColor('#22d3ee'),
        'timeline_node': HexColor('#fbbf24'),
    }

    POSITIVE_FACTORS = [
        'admit_mistake',
        'mind_change',
        'share_credit',
        'learner_mindset',
        'feedback_acceptance',
        'support_growth',
        'praise_handling',
    ]

    DETECTION_FACTORS = ['brag_flag', 'blame_shift', 'know_it_all']

    FACTOR_INFO = {
        'admit_mistake': {
            'name': 'Admit Mistake',
            'description': 'Owns errors quickly and clearly.',
        },
        'mind_change': {
            'name': 'Mind Change',
            'description': 'Re-evaluates opinions when presented with new evidence.',
        },
        'share_credit': {
            'name': 'Share Credit',
            'description': 'Recognizes contributions from others.',
        },
        'learner_mindset': {
            'name': 'Learner Mindset',
            'description': 'Shows curiosity and commitment to growth.',
        },
        'feedback_acceptance': {
            'name': 'Feedback Acceptance',
            'description': 'Receives feedback with openness and follow-through.',
        },
        'support_growth': {
            'name': 'Support Growth',
            'description': 'Actively enables others to develop.',
        },
        'praise_handling': {
            'name': 'Praise Handling',
            'description': 'Handles praise with gratitude and humility.',
        },
        'brag_flag': {
            'name': 'Brag Flag',
            'description': 'Detects over-selling or self-promotion (lower is better).',
        },
        'blame_shift': {
            'name': 'Blame Shift',
            'description': 'Detects deflection or excuse-making (lower is better).',
        },
        'know_it_all': {
            'name': 'Know It All',
            'description': 'Detects closed-minded or dismissive tone (lower is better).',
        },
    }

    FACTOR_RECOMMENDATIONS = {
        'admit_mistake': 'Build habits to surface your own missteps early and clarify the corrective actions you lead.',
        'mind_change': 'Share more anecdotes that show how feedback changed your direction or thinking.',
        'share_credit': 'Name the teammates and stakeholders who helped hit the goal to reinforce collaboration.',
        'learner_mindset': 'Highlight recent lessons, classes, or experiments that sharpened your craft.',
        'feedback_acceptance': 'Describe how you request, absorb, and act on tough feedback in the moment.',
        'support_growth': 'Offer concrete examples of mentoring peers or unlocking resources for others.',
        'praise_handling': 'Balance pride with appreciation—call out the team, and connect praise to shared values.',
        'brag_flag': 'Dial back superlatives and focus on impact, collaboration, and what you learned.',
        'blame_shift': 'Emphasize ownership, what you controlled, and how you repaired downstream effects.',
        'know_it_all': 'Invite alternate views and show how you explore options before committing.',
    }

    SCORE_THRESHOLDS = {
        'excellent': 8.0,
        'good': 5.0,
    }

    def __init__(self) -> None:
        self.styles = self._create_styles()
        logger.info("Initialized ReportGeneratorV2 with dark theme redesign")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def generate_report(self, session_data: Dict[str, Any], output_path: str) -> str:
        """Generate the PDF report and return its absolute path."""

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        doc = SimpleDocTemplate(
            str(output_file),
            pagesize=letter,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
            leftMargin=0.75 * inch,
            rightMargin=0.75 * inch,
        )

        factor_entries = self._collect_factor_entries(session_data)
        factor_summary = self._summarize_factors(factor_entries)
        question_summary = self._summarize_questions(session_data)

        story: List[Any] = []
        story.extend(self._build_header(session_data))
        story.extend(self._build_executive_summary(session_data, factor_summary, question_summary))
        story.append(PageBreak())
        story.extend(self._build_factor_analysis(factor_summary))
        story.append(PageBreak())
        story.extend(self._build_questions_section(question_summary))
        story.append(PageBreak())
        story.extend(self._build_recommendations(factor_summary))

        doc.build(
            story,
            onFirstPage=self._draw_background,
            onLaterPages=self._draw_background,
        )

        return str(output_file.absolute())

    # ------------------------------------------------------------------
    # Layout helpers
    # ------------------------------------------------------------------
    def _draw_background(self, canv, doc) -> None:
        """Apply dark background and footer page number."""

        colors = self.COLORS
        canv.saveState()
        canv.setFillColor(colors['bg_dark'])
        canv.rect(0, 0, doc.pagesize[0], doc.pagesize[1], fill=1, stroke=0)

        canv.setFillColor(colors['text_muted'])
        canv.setFont('Helvetica', 9)
        canv.drawRightString(doc.pagesize[0] - doc.rightMargin, 0.5 * inch, f"Page {doc.page}")
        canv.restoreState()

    def _create_styles(self) -> Dict[str, ParagraphStyle]:
        base = getSampleStyleSheet()
        colors = self.COLORS

        return {
            'Title': ParagraphStyle(
                'Title',
                parent=base['Heading1'],
                fontSize=24,
                leading=28,
                textColor=colors['header'],
                spaceAfter=4,
                alignment=TA_LEFT,
                fontName='Helvetica-Bold',
            ),
            'Subtitle': ParagraphStyle(
                'Subtitle',
                parent=base['Normal'],
                fontSize=11,
                leading=14,
                textColor=colors['text_muted'],
                spaceAfter=18,
            ),
            'SectionHeader': ParagraphStyle(
                'SectionHeader',
                parent=base['Heading2'],
                fontSize=18,
                leading=22,
                textColor=colors['accent'],
                spaceBefore=6,
                spaceAfter=12,
                fontName='Helvetica-Bold',
            ),
            'SubsectionHeader': ParagraphStyle(
                'SubsectionHeader',
                parent=base['Heading3'],
                fontSize=14,
                leading=18,
                textColor=colors['text_secondary'],
                spaceBefore=12,
                spaceAfter=6,
                fontName='Helvetica-Bold',
            ),
            'BodyText': ParagraphStyle(
                'BodyText',
                parent=base['BodyText'],
                fontSize=11,
                leading=16,
                textColor=colors['text_secondary'],
                spaceAfter=6,
            ),
            'BodyMuted': ParagraphStyle(
                'BodyMuted',
                parent=base['BodyText'],
                fontSize=10,
                leading=14,
                textColor=colors['text_muted'],
                spaceAfter=4,
            ),
            'MetricValue': ParagraphStyle(
                'MetricValue',
                parent=base['Heading1'],
                fontSize=32,
                leading=36,
                textColor=colors['text_secondary'],
                alignment=TA_CENTER,
                fontName='Helvetica-Bold',
            ),
            'MetricLabel': ParagraphStyle(
                'MetricLabel',
                parent=base['Normal'],
                fontSize=10,
                leading=12,
                textColor=colors['text_muted'],
                alignment=TA_CENTER,
            ),
            'TableLabel': ParagraphStyle(
                'TableLabel',
                parent=base['Normal'],
                fontSize=10,
                leading=12,
                textColor=colors['text_secondary'],
                fontName='Helvetica-Bold',
            ),
            'TableValue': ParagraphStyle(
                'TableValue',
                parent=base['Normal'],
                fontSize=10,
                leading=14,
                textColor=colors['text_secondary'],
            ),
            'QuoteContext': ParagraphStyle(
                'QuoteContext',
                parent=base['Normal'],
                fontSize=10,
                leading=14,
                textColor=colors['accent'],
                fontName='Helvetica-Bold',
                spaceAfter=4,
            ),
            'QuoteText': ParagraphStyle(
                'QuoteText',
                parent=base['Normal'],
                fontSize=10,
                leading=14,
                textColor=colors['text_secondary'],
                leftIndent=6,
                rightIndent=6,
                alignment=TA_JUSTIFY,
                fontName='Helvetica-Oblique',
            ),
            'Bullet': ParagraphStyle(
                'Bullet',
                parent=base['Normal'],
                fontSize=10,
                leading=14,
                textColor=colors['text_secondary'],
                leftIndent=10,
            ),
        }

    # ------------------------------------------------------------------
    # Data preparation helpers
    # ------------------------------------------------------------------
    def _collect_factor_entries(self, session_data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
        factor_entries: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        questions = session_data.get('questions', [])

        for idx, question in enumerate(questions):
            factor_scores = question.get('factor_scores', {}) or {}
            q_meta = question.get('question', {})
            question_text = (
                question.get('question_text')
                or q_meta.get('question_text')
                or 'No question text provided'
            )
            answer_text = (
                question.get('answer')
                or question.get('response_text')
                or q_meta.get('answer', '')
            )

            for factor_name, raw_score in factor_scores.items():
                if isinstance(raw_score, dict):
                    score = float(raw_score.get('score') or raw_score.get('average_score') or 0.0)
                    justification = raw_score.get('justification', '')
                    evidence_spans = raw_score.get('evidence_spans', []) or []
                    confidence = raw_score.get('confidence')
                else:
                    score = float(raw_score)
                    justification = ''
                    evidence_spans = []
                    confidence = None

                factor_entries[factor_name].append(
                    {
                        'question_idx': idx,
                        'question_num': question.get('question_num', idx) + 1,
                        'question_text': question_text,
                        'answer_text': answer_text,
                        'score': score,
                        'justification': justification,
                        'evidence_spans': evidence_spans,
                        'confidence': confidence,
                    }
                )

        if not factor_entries:
            cumulative = session_data.get('cumulative_scores', {}) or {}
            for factor_name, raw_score in cumulative.items():
                if isinstance(raw_score, dict):
                    score = float(raw_score.get('average_score', 0.0))
                else:
                    score = float(raw_score or 0.0)

                factor_entries[factor_name].append(
                    {
                        'question_idx': 0,
                        'question_num': 0,
                        'question_text': 'No question data available',
                        'answer_text': '',
                        'score': score,
                        'justification': '',
                        'evidence_spans': [],
                        'confidence': None,
                    }
                )

        return factor_entries

    def _summarize_factors(self, factor_entries: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Dict[str, Any]]:
        summary: Dict[str, Dict[str, Any]] = {}

        for factor, entries in factor_entries.items():
            if not entries:
                continue

            raw_avg = sum(e['score'] for e in entries) / len(entries)
            display_score = self._adjust_score_for_display(factor, raw_avg)

            summary[factor] = {
                'score': round(display_score, 1),
                'raw_average': raw_avg,
                'entries': entries,
                'justifications': [e['justification'] for e in entries if e.get('justification')],
            }

        return summary

    def _summarize_questions(self, session_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        questions = session_data.get('questions', [])
        results: List[Dict[str, Any]] = []

        for idx, question in enumerate(questions):
            q_meta = question.get('question', {})
            question_text = (
                question.get('question_text')
                or q_meta.get('question_text')
                or f'Question {idx + 1}'
            )
            answer_text = (
                question.get('answer')
                or question.get('response_text')
                or ''
            )

            factor_scores: List[float] = []
            factor_labels: List[Tuple[str, float]] = []

            for factor_name, raw_score in (question.get('factor_scores', {}) or {}).items():
                score = float(raw_score.get('score', raw_score)) if isinstance(raw_score, dict) else float(raw_score)
                adjusted = self._adjust_score_for_display(factor_name, score)
                factor_scores.append(adjusted)
                label = self.FACTOR_INFO.get(factor_name, {}).get('name', factor_name.replace('_', ' ').title())
                factor_labels.append((label, adjusted))

            avg_score = round(sum(factor_scores) / len(factor_scores), 1) if factor_scores else None
            factor_labels.sort(key=lambda item: item[1], reverse=True)

            results.append(
                {
                    'index': idx,
                    'question_num': question.get('question_num', idx) + 1,
                    'question_text': question_text,
                    'answer_text': answer_text,
                    'score': avg_score,
                    'factor_labels': [label for label, _ in factor_labels[:4]],
                }
            )

        return results

    @staticmethod
    def _adjust_score_for_display(factor_name: str, score: float) -> float:
        if factor_name in ReportGeneratorV2.DETECTION_FACTORS:
            return round(10.0 - score, 2)
        return round(score, 2)

    def _score_category(self, score: float) -> Tuple[str, HexColor]:
        if score >= self.SCORE_THRESHOLDS['excellent']:
            return 'Excellent', self.COLORS['score_high']
        if score >= self.SCORE_THRESHOLDS['good']:
            return 'Good', self.COLORS['score_medium']
        return 'Needs Focus', self.COLORS['score_low']

    # ------------------------------------------------------------------
    # Section builders
    # ------------------------------------------------------------------
    def _build_header(self, session_data: Dict[str, Any]) -> List[Any]:
        elements: List[Any] = []
        styles = self.styles

        title = Paragraph('Humility Interview Report', styles['Title'])
        elements.append(title)

        candidate = session_data.get('candidate_name', 'Candidate')
        timestamp = session_data.get('end_time') or session_data.get('start_time')
        if timestamp:
            try:
                dt = datetime.fromisoformat(timestamp)
                formatted = dt.strftime('%B %d, %Y · %I:%M %p')
            except ValueError:
                formatted = timestamp
        else:
            formatted = datetime.now().strftime('%B %d, %Y · %I:%M %p')

        subtitle = Paragraph(f'{candidate} · {formatted}', styles['Subtitle'])
        elements.append(subtitle)
        return elements

    def _build_executive_summary(
        self,
        session_data: Dict[str, Any],
        factor_summary: Dict[str, Dict[str, Any]],
        question_summary: List[Dict[str, Any]],
    ) -> List[Any]:
        styles = self.styles
        colors = self.COLORS
        elements: List[Any] = []

        elements.append(Paragraph('Executive Summary', styles['SectionHeader']))

        overall = session_data.get('overall_score')
        if overall is None:
            scores = [info['score'] for info in factor_summary.values()]
            overall = round(sum(scores) / len(scores), 1) if scores else 0.0
        else:
            overall = round(float(overall), 1)

        cat_label, cat_color = self._score_category(overall)

        factor_names = [self.FACTOR_INFO.get(f, {}).get('name', f.title()) for f in factor_summary.keys()]
        factor_scores = [info['score'] for info in factor_summary.values()]

        radar_chart = self._create_radar_chart(factor_names, factor_scores)
        gauge = self._create_score_gauge(overall)
        summary_stack: List[Any] = [gauge, Spacer(1, 0.1 * inch)]
        summary_stack.append(Paragraph(f'<font color="{cat_color.hexval()}"><b>{overall:.1f}/10 Overall Humility</b></font>', styles['TableValue']))
        summary_stack.append(Paragraph(f'{cat_label} profile across humility factors.', styles['BodyMuted']))
        summary_stack.append(Paragraph(
            'Derived from behavioural evidence scored by 10 humility indicators (green = strengths, red = risk).',
            styles['BodyMuted'],
        ))

        score_panel = Table([[summary_stack, radar_chart]], colWidths=[3.3 * inch, 3.2 * inch])
        score_panel.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, -1), colors['bg_panel']),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 14),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 14),
                    ('TOPPADDING', (0, 0), (-1, -1), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                    ('INNERGRID', (0, 0), (-1, -1), 0.25, colors['border']),
                    ('BOX', (0, 0), (-1, -1), 0.75, colors['border']),
                ]
            )
        )
        elements.append(score_panel)
        elements.append(Spacer(1, 0.2 * inch))

        classification_rows: List[List[Any]] = []
        buckets = [
            ('Excellent (8-10)', lambda s: s >= 8.0),
            ('Needs Focus (1-4)', lambda s: s < 5.0),
        ]
        for heading, predicate in buckets:
            labels = [
                self.FACTOR_INFO.get(name, {}).get('name', name.title())
                for name, info in factor_summary.items()
                if predicate(info['score'])
            ]
            text = ', '.join(labels) if labels else '—'
            classification_rows.append(
                [Paragraph(f'<b>{heading}</b>', styles['TableLabel']), Paragraph(text, styles['TableValue'])]
            )

        category_table = Table(classification_rows, colWidths=[2.5 * inch, 4.0 * inch])
        category_table.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, -1), colors['bg_section']),
                    ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors['bg_section'], colors['bg_panel_alt']]),
                    ('LEFTPADDING', (0, 0), (-1, -1), 12),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                    ('TOPPADDING', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors['border']),
                ]
            )
        )
        elements.append(category_table)
        elements.append(Spacer(1, 0.2 * inch))

        dashboard = self._build_visual_dashboard(factor_names, factor_scores)
        elements.append(dashboard)
        elements.append(Spacer(1, 0.25 * inch))

        timeline = self._create_progress_timeline(question_summary)
        elements.append(Paragraph('Interview Flow', styles['SubsectionHeader']))
        elements.append(timeline)
        elements.append(Spacer(1, 0.15 * inch))
        elements.append(
            Paragraph(
                'Shows how humility themes surfaced across each question, color-coded by relative strength.',
                styles['BodyMuted'],
            )
        )

        return elements

    def _build_visual_dashboard(self, factor_names: List[str], factor_scores: List[float]) -> Table:
        colors = self.COLORS

        bars = self._create_score_distribution_chart(factor_names, factor_scores)

        dashboard = Table([[bars]], colWidths=[6.5 * inch])
        dashboard.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, -1), colors['bg_section']),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 12),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                    ('TOPPADDING', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                    ('GRID', (0, 0), (-1, -1), 0.4, colors['border']),
                ]
            )
        )
        return dashboard

    def _build_factor_analysis(self, factor_summary: Dict[str, Dict[str, Any]]) -> List[Any]:
        styles = self.styles
        colors = self.COLORS
        elements: List[Any] = []

        elements.append(Paragraph('Detailed Factor Evidence', styles['SectionHeader']))
        elements.append(
            Paragraph(
                'Single-table view of all humility factors with supporting evidence, candidate quotes, and scoring impact.',
                styles['BodyMuted'],
            )
        )
        elements.append(Spacer(1, 0.15 * inch))

        headers = [
            Paragraph('<b>Factor & Score</b>', styles['TableLabel']),
            Paragraph('<b>Question</b>', styles['TableLabel']),
            Paragraph('<b>Evidence Type</b>', styles['TableLabel']),
            Paragraph('<b>Candidate Quote</b>', styles['TableLabel']),
            Paragraph('<b>Evidence Reason</b>', styles['TableLabel']),
            Paragraph('<b>Impact</b>', styles['TableLabel']),
        ]

        table_data: List[List[Any]] = [headers]

        sorted_factors = sorted(
            factor_summary.items(),
            key=lambda item: item[1]['score'],
            reverse=True,
        )

        for factor_name, data in sorted_factors:
            entries = data.get('entries', [])
            score = data.get('score', 0.0)
            cat_label, cat_color = self._score_category(score)
            factor_raw_label = self.FACTOR_INFO.get(factor_name, {}).get('name', factor_name.title())
            factor_label = html.escape(factor_raw_label)
            factor_header = Paragraph(
                f'<b>{factor_label}</b><br/><font color="{cat_color.hexval()}">{score:.1f}/10 · {html.escape(cat_label)}</font>',
                styles['TableValue'],
            )

            if not entries:
                table_data.append(
                    [
                        factor_header,
                        Paragraph('—', styles['TableValue']),
                        Paragraph('→ Neutral observation', styles['TableValue']),
                        Paragraph('No quotes captured.', styles['TableValue']),
                        Paragraph('Evidence unavailable.', styles['TableValue']),
                        Paragraph('+0.0', styles['TableValue']),
                    ]
                )
                continue

            factor_reason_text = next((j for j in data.get('justifications', []) if j), '')
            if not factor_reason_text:
                factor_reason_text = next((entry.get('justification') for entry in entries if entry.get('justification')), '')
            if not factor_reason_text:
                factor_reason_text = self._generate_fallback_reason(factor_name, entries)
            reason_snippet = html.escape(self._truncate_text(factor_reason_text, 220))

            first_row = True
            for entry in entries:

                spans = entry.get('evidence_spans') or [None]
                adjusted_score = self._adjust_score_for_display(factor_name, entry.get('score', 0.0))
                impact_total = adjusted_score - 5.0
                impact_per_span = impact_total / max(len(spans), 1)

                for idx, span in enumerate(spans):
                    if span and span.get('text'):
                        quote_text = span['text'].strip()
                    else:
                        quote_text = self._derive_quote_from_entry(entry)

                    quote_para = Paragraph(
                        f'"{html.escape(self._truncate_text(quote_text, 180))}"',
                        styles['TableValue'],
                    )

                    impact_value = impact_per_span if span else impact_total
                    impact_label = self._impact_label(impact_value)

                    strength_note = ''
                    if span:
                        strength = span.get('strength') or ''
                        if strength:
                            strength_note = f"<br/><font size=8 color='{colors['text_muted'].hexval()}'>Signal: {strength.title()}</font>"

                    evidence_para = Paragraph(f'{impact_label}{strength_note}', styles['TableValue'])

                    reason_cell = Paragraph(reason_snippet, styles['TableValue']) if first_row and idx == 0 else Paragraph('&nbsp;', styles['TableValue'])

                    row = [
                        factor_header if first_row and idx == 0 else Paragraph('&nbsp;', styles['TableValue']),
                        Paragraph(f"Q{entry.get('question_num', 0)}", styles['TableValue']),
                        evidence_para,
                        quote_para,
                        reason_cell,
                        Paragraph(f'{impact_value:+.1f}', styles['TableValue']),
                    ]
                    table_data.append(row)

                    first_row = False

        if len(table_data) == 1:
            table_data.append(
                [
                    Paragraph('No factor data recorded.', styles['TableValue']),
                    Paragraph('—', styles['TableValue']),
                    Paragraph('—', styles['TableValue']),
                    Paragraph('—', styles['TableValue']),
                    Paragraph('—', styles['TableValue']),
                    Paragraph('+0.0', styles['TableValue']),
                ]
            )

        table = Table(
            table_data,
            colWidths=[1.25 * inch, 0.7 * inch, 1.0 * inch, 2.05 * inch, 1.1 * inch, 0.4 * inch],
            repeatRows=1,
        )
        table.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, 0), colors['table_header']),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors['text_primary']),
                    ('BACKGROUND', (0, 1), (-1, -1), colors['bg_panel']),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors['bg_panel'], colors['bg_panel_alt']]),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors['border']),
                    ('LEFTPADDING', (0, 0), (-1, -1), 8),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ]
            )
        )

        elements.append(table)
        elements.append(Spacer(1, 0.25 * inch))

        return elements

    def _build_questions_section(self, question_summary: List[Dict[str, Any]]) -> List[Any]:
        styles = self.styles
        elements: List[Any] = []

        elements.append(Paragraph('Interview Questions & Answers', styles['SectionHeader']))
        elements.append(Paragraph('Complete transcript excerpts from the session.', styles['BodyMuted']))
        elements.append(Spacer(1, 0.15 * inch))

        for question in question_summary:
            q_number = question.get('question_num', 0)
            question_text = question.get('question_text', 'No question text provided')
            answer_text = question.get('answer_text', '').strip() or 'No response recorded.'

            question_para = Paragraph(
                f'<b>Question {q_number}</b>: {html.escape(question_text)}',
                styles['TableValue'],
            )
            escaped_answer = html.escape(answer_text).replace('\n', '<br/>')
            answer_para = Paragraph(escaped_answer, styles['QuoteText'])

            elements.append(question_para)
            elements.append(answer_para)
            elements.append(Spacer(1, 0.2 * inch))

        return elements

    def _build_recommendations(self, factor_summary: Dict[str, Dict[str, Any]]) -> List[Any]:
        styles = self.styles
        colors = self.COLORS
        elements: List[Any] = []

        elements.append(Paragraph('Recommendations', styles['SectionHeader']))

        improvements = sorted(factor_summary.items(), key=lambda item: item[1]['score'])
        low_factors = [item for item in improvements if item[1]['score'] < 7.0][:3]
        strengths = [item for item in sorted(factor_summary.items(), key=lambda i: i[1]['score'], reverse=True)][:3]

        rec_rows = []
        for factor_name, info in low_factors:
            label = self.FACTOR_INFO.get(factor_name, {}).get('name', factor_name.title())
            recommendation = self.FACTOR_RECOMMENDATIONS.get(
                factor_name,
                'Double down on specific examples that demonstrate this humility behaviour.',
            )
            rec_rows.append(
                [
                    Paragraph(f"<b>{label}</b> — {info['score']:.1f}/10", styles['TableValue']),
                    Paragraph(recommendation, styles['TableValue']),
                ]
            )

        if not rec_rows:
            rec_rows.append(
                [
                    Paragraph('No critical gaps detected.', styles['TableValue']),
                    Paragraph('Maintain current behaviours and continue sharing tangible examples.', styles['TableValue']),
                ]
            )

        rec_table = Table(
            [[Paragraph('<b>Development Area</b>', styles['TableLabel']), Paragraph('<b>Suggested Focus</b>', styles['TableLabel'])]] + rec_rows,
            colWidths=[2.7 * inch, 3.8 * inch],
        )
        rec_table.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, 0), colors['table_header']),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors['text_primary']),
                    ('BACKGROUND', (0, 1), (-1, -1), colors['bg_panel']),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors['bg_panel'], colors['bg_panel_alt']]),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors['border']),
                    ('LEFTPADDING', (0, 0), (-1, -1), 10),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                    ('TOPPADDING', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(rec_table)
        elements.append(Spacer(1, 0.25 * inch))

        if strengths:
            bullet_lines = []
            for factor_name, info in strengths:
                label = self.FACTOR_INFO.get(factor_name, {}).get('name', factor_name.title())
                bullet_lines.append(f"• {label} — leverage this tone in leadership settings.")

            strengths_text = '<br/>'.join(bullet_lines)
            strengths_table = Table(
                [[Paragraph('<b>Strengths to Leverage</b>', styles['TableLabel'])], [Paragraph(strengths_text, styles['TableValue'])]],
                colWidths=[6.5 * inch],
            )
            strengths_table.setStyle(
                TableStyle(
                    [
                        ('BACKGROUND', (0, 0), (-1, 0), colors['table_header']),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors['text_primary']),
                        ('BACKGROUND', (0, 1), (-1, 1), colors['bg_section']),
                        ('LEFTPADDING', (0, 0), (-1, -1), 10),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors['border']),
                    ]
                )
            )
            elements.append(strengths_table)

        return elements

    # ------------------------------------------------------------------
    # Visual builders
    # ------------------------------------------------------------------
    def _create_score_gauge(self, score: float) -> Drawing:
        colors = self.COLORS
        width, height = 240, 140
        drawing = Drawing(width, height)
        center_x, center_y = width / 2, height - 20
        radius = 90

        segments = [
            (0, 60, colors['score_low']),
            (60, 120, colors['score_medium']),
            (120, 180, colors['score_high']),
        ]

        for start, end, color in segments:
            wedge = Wedge(center_x, center_y, radius, 180 - end, 180 - start)
            wedge.fillColor = color
            wedge.strokeColor = colors['bg_dark']
            wedge.strokeWidth = 0
            drawing.add(wedge)

        inner = Wedge(center_x, center_y, radius - 20, 0, 180)
        inner.fillColor = colors['bg_dark']
        inner.strokeColor = colors['bg_dark']
        drawing.add(inner)

        angle = radians(180 - max(0.0, min(10.0, score)) / 10.0 * 180.0)
        pointer_length = radius - 28
        end_x = center_x + pointer_length * cos(angle)
        end_y = center_y + pointer_length * sin(angle)
        needle = Line(center_x, center_y, end_x, end_y)
        needle.strokeColor = colors['header']
        needle.strokeWidth = 3
        drawing.add(needle)

        hub = Circle(center_x, center_y, 6)
        hub.fillColor = colors['header']
        hub.strokeColor = colors['header']
        drawing.add(hub)

        for deg, text in [(0, '1'), (90, '5'), (180, '10')]:
            rad = radians(180 - deg)
            label_x = center_x + (radius - 5) * cos(rad)
            label_y = center_y + (radius - 5) * sin(rad)
            lbl = String(label_x - 6, label_y - 4, text)
            lbl.fontName = 'Helvetica'
            lbl.fontSize = 9
            lbl.fillColor = colors['text_secondary']
            drawing.add(lbl)

        value_label = String(center_x - 25, 25, f'{score:.1f}/10')
        value_label.fontName = 'Helvetica-Bold'
        value_label.fontSize = 16
        value_label.fillColor = colors['text_secondary']
        drawing.add(value_label)

        caption = String(center_x - 40, 10, 'Overall Humility')
        caption.fontName = 'Helvetica'
        caption.fontSize = 9
        caption.fillColor = colors['text_muted']
        drawing.add(caption)

        return drawing

    def _create_radar_chart(self, factor_names: List[str], factor_scores: List[float]) -> Drawing:
        drawing = Drawing(260, 260)
        colors = self.COLORS

        scores = list(factor_scores) if factor_scores else []
        labels = list(factor_names) if factor_names else []

        if not scores:
            scores = [0.0, 0.0, 0.0, 0.0, 0.0]
            labels = labels or ['Factor A', 'Factor B', 'Factor C', 'Factor D', 'Factor E']

        count = max(len(scores), 3)
        if len(scores) != count:
            # Pad to ensure polygons close smoothly when sparse
            diff = count - len(scores)
            scores.extend([0.0] * diff)
            labels.extend([f'Factor {len(labels) + i + 1}' for i in range(diff)])

        center_x = 130
        center_y = 130
        radius = 95
        angle_step = 360.0 / count

        def polar_point(value: float, max_value: float, angle_deg: float) -> Tuple[float, float]:
            ratio = 0 if max_value == 0 else max(0.0, min(value / max_value, 1.0))
            rad = radians(90 + angle_deg)
            return (
                center_x + radius * ratio * cos(rad),
                center_y + radius * ratio * sin(rad),
            )

        # Background grid
        for level in [0.25, 0.5, 0.75, 1.0]:
            points: List[float] = []
            for idx in range(count):
                angle = idx * angle_step
                x, y = polar_point(level * 10, 10, angle)
                points.extend([x, y])
            polygon = Polygon(points)
            polygon.strokeColor = colors['border_light']
            polygon.strokeWidth = 0.3
            polygon.fillColor = None
            drawing.add(polygon)

        # Radial lines and labels
        for idx in range(count):
            angle = idx * angle_step
            axis_x, axis_y = polar_point(10, 10, angle)
            axis = Line(center_x, center_y, axis_x, axis_y)
            axis.strokeColor = colors['border_light']
            axis.strokeWidth = 0.4
            drawing.add(axis)

            rad = radians(90 + angle)
            label_distance = radius + 14
            label_x = center_x + label_distance * cos(rad)
            label_y = center_y + label_distance * sin(rad)
            label = labels[idx] if idx < len(labels) else f'Factor {idx + 1}'
            label_text = String(label_x - 18, label_y - 4, label)
            label_text.fontName = 'Helvetica'
            label_text.fontSize = 8
            label_text.fillColor = colors['text_secondary']
            drawing.add(label_text)

        # Threshold polygon (7/10)
        threshold_points: List[float] = []
        for idx in range(count):
            angle = idx * angle_step
            x, y = polar_point(7, 10, angle)
            threshold_points.extend([x, y])
        threshold_polygon = Polygon(threshold_points)
        threshold_polygon.strokeColor = colors['border_light']
        threshold_polygon.strokeWidth = 0.6
        threshold_polygon.fillColor = None
        drawing.add(threshold_polygon)

        # Candidate score polygon
        candidate_points: List[float] = []
        for idx in range(count):
            angle = idx * angle_step
            score = scores[idx] if idx < len(scores) else 0.0
            x, y = polar_point(score, 10, angle)
            candidate_points.extend([x, y])
        candidate_polygon = Polygon(candidate_points)
        candidate_polygon.strokeColor = colors['accent']
        candidate_polygon.strokeWidth = 1.4
        candidate_polygon.fillColor = Color(
            colors['accent'].red,
            colors['accent'].green,
            colors['accent'].blue,
            alpha=0.25,
        )
        drawing.add(candidate_polygon)

        title = String(70, 240, 'Factor Radar (target ≥7)')
        title.fontName = 'Helvetica-Bold'
        title.fontSize = 11
        title.fillColor = colors['text_secondary']
        drawing.add(title)
        return drawing

    def _create_score_distribution_chart(self, factor_names: List[str], factor_scores: List[float]) -> Drawing:
        drawing = Drawing(260, 260)
        colors = self.COLORS

        chart = HorizontalBarChart()
        chart.x = 80
        chart.y = 30
        chart.height = 200
        chart.width = 160
        chart.data = [factor_scores] if factor_scores else [[0]]
        chart.categoryAxis.categoryNames = factor_names or ['Factor']
        chart.categoryAxis.labels.fillColor = colors['text_secondary']
        chart.categoryAxis.labels.fontSize = 8
        chart.valueAxis.valueMin = 0
        chart.valueAxis.valueMax = 10
        chart.valueAxis.valueStep = 2
        chart.valueAxis.strokeColor = colors['border']
        chart.valueAxis.labels.fillColor = colors['text_muted']
        chart.bars[0].fillColor = colors['accent_alt']
        chart.bars[0].strokeColor = colors['border']

        drawing.add(chart)
        title = String(40, 240, 'Score Distribution by Factor')
        title.fontName = 'Helvetica-Bold'
        title.fontSize = 11
        title.fillColor = colors['text_secondary']
        drawing.add(title)
        return drawing

    def _create_progress_timeline(self, question_summary: List[Dict[str, Any]]) -> Drawing:
        width, height = 480, 110
        drawing = Drawing(width, height)
        colors = self.COLORS

        if not question_summary:
            return drawing

        left, right = 30, width - 30
        step = (right - left) / max(len(question_summary) - 1, 1)
        base_y = 40

        base_line = Line(left, base_y, right, base_y)
        base_line.strokeColor = colors['timeline']
        base_line.strokeWidth = 1.2
        drawing.add(base_line)

        for idx, question in enumerate(question_summary):
            x = left + step * idx
            score = question.get('score') or 0
            _, color = self._score_category(score)
            node = Circle(x, base_y, 6)
            node.fillColor = color
            node.strokeColor = colors['timeline']
            node.strokeWidth = 1
            drawing.add(node)

            label = String(x - 8, base_y - 14, f"Q{question['question_num']}")
            label.fontName = 'Helvetica-Bold'
            label.fontSize = 9
            label.fillColor = colors['text_secondary']
            drawing.add(label)

            score_text = String(x - 12, base_y + 12, f"{score:.1f}")
            score_text.fontName = 'Helvetica'
            score_text.fontSize = 8
            score_text.fillColor = colors['text_muted']
            drawing.add(score_text)

        title = String(150, 90, 'Question Progression (higher is stronger humility signal)')
        title.fontName = 'Helvetica'
        title.fontSize = 10
        title.fillColor = colors['text_secondary']
        drawing.add(title)

        return drawing

    # ------------------------------------------------------------------
    # Utility helpers
    # ------------------------------------------------------------------
    def _format_confidence(self, confidence: Optional[float]) -> str:
        if confidence is None:
            return '—'
        return f'{confidence:.0%}'

    def _generate_fallback_reason(self, factor_name: str, entries: List[Dict[str, Any]]) -> str:
        if not entries:
            return 'Model justification not provided.'

        key_entry = max(entries, key=lambda e: abs(self._adjust_score_for_display(factor_name, e.get('score', 0.0)) - 5.0))
        spans = key_entry.get('evidence_spans') or []

        if spans:
            primary_span = spans[0]
            quote = primary_span.get('text', '').strip() or self._derive_quote_from_entry(key_entry)
            signal = primary_span.get('strength', '')
            label = self._impact_label(self._adjust_score_for_display(factor_name, key_entry.get('score', 0.0)) - 5.0)
            signal_text = f" ({signal.title()} signal)" if signal else ''
            return f'{label} supported by "{quote}"{signal_text}.'.strip()

        quote = self._derive_quote_from_entry(key_entry)
        return f'Score driven by response segment "{quote}".'

    def _derive_quote_from_entry(self, entry: Dict[str, Any]) -> str:
        answer = entry.get('answer_text', '')
        if not answer:
            return 'No transcript available.'
        sentences = re.split(r'(?<=[.!?])\s+', answer)
        snippet = sentences[0] if sentences else answer
        snippet = snippet.strip()
        return snippet[:180] + ('…' if len(snippet) > 180 else '')

    def _impact_label(self, impact: float) -> str:
        if impact >= 1.0:
            return '✓ Positive signal'
        if impact <= -1.0:
            return '✗ Negative signal'
        return '→ Neutral observation'

    def _truncate_text(self, text: str, length: int) -> str:
        if not text:
            return '—'
        text = text.strip()
        if len(text) <= length:
            return text
        return text[: length - 3] + '...'

    def __repr__(self) -> str:  # pragma: no cover
        return 'ReportGeneratorV2(format=PDF, theme=dark_pro)'
