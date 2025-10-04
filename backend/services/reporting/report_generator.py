"""
Professional PDF Report Generator for Interview Analysis.

This module generates comprehensive interview analysis reports matching the exact
format and styling of the reference PDF, including:
- Professional header with candidate info
- Core behavioral traits visualization
- Detailed agent scores table
- Question-by-question analysis with metrics
- Visual score bars and charts
- Consistent styling and formatting
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path
from collections import defaultdict

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, Frame, PageTemplate
)
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor


logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Generate professional PDF reports for interview analysis.

    Features:
    - Exact matching of reference PDF format
    - Professional blue/dark theme (#2E86AB accent)
    - Score visualizations and tables
    - Question-by-question analysis
    - Evidence and justification display
    - Page numbering and headers
    """

    # Color scheme matching the reference PDF
    COLORS = {
        'primary_blue': HexColor('#2E86AB'),
        'dark_bg': HexColor('#1A1A1A'),
        'darker_bg': HexColor('#0D0D0D'),
        'card_bg': HexColor('#2A2A2A'),
        'text_light': HexColor('#E0E0E0'),
        'text_dim': HexColor('#A0A0A0'),
        'success_green': HexColor('#4CAF50'),
        'warning_yellow': HexColor('#FFC107'),
        'error_red': HexColor('#F44336'),
        'score_low': HexColor('#EF5350'),
        'score_mid': HexColor('#FFA726'),
        'score_high': HexColor('#66BB6A'),
    }

    # Factor display names
    FACTOR_NAMES = {
        'admit_mistake': 'AdmitMistake',
        'mind_change': 'MindChange',
        'share_credit': 'ShareCredit',
        'learner_mindset': 'LearnerMindset',
        'brag_flag': 'BragFlag',
        'blame_shift': 'BlameShift',
        'know_it_all': 'KnowItAll',
        'feedback_acceptance': 'FeedbackAcceptance',
        'support_growth': 'SupportGrowth',
        'praise_handling': 'PraiseHandling',
    }

    def __init__(self):
        """Initialize the report generator."""
        self.styles = self._create_styles()
        logger.info("Initialized ReportGenerator")

    def _create_styles(self) -> Dict[str, ParagraphStyle]:
        """Create custom paragraph styles for the report."""
        styles = getSampleStyleSheet()

        custom_styles = {
            'Title': ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=28,
                textColor=self.COLORS['primary_blue'],
                spaceAfter=6,
                alignment=TA_LEFT,
                fontName='Helvetica-Bold'
            ),
            'Subtitle': ParagraphStyle(
                'CustomSubtitle',
                parent=styles['Normal'],
                fontSize=11,
                textColor=self.COLORS['text_dim'],
                spaceAfter=20,
                alignment=TA_LEFT
            ),
            'SectionHeader': ParagraphStyle(
                'SectionHeader',
                parent=styles['Heading2'],
                fontSize=20,
                textColor=self.COLORS['primary_blue'],
                spaceAfter=12,
                spaceBefore=20,
                fontName='Helvetica-Bold'
            ),
            'QuestionText': ParagraphStyle(
                'QuestionText',
                parent=styles['Normal'],
                fontSize=13,
                textColor=self.COLORS['primary_blue'],
                spaceAfter=8,
                fontName='Helvetica-Bold',
                leading=16
            ),
            'ResponseText': ParagraphStyle(
                'ResponseText',
                parent=styles['Normal'],
                fontSize=10,
                textColor=self.COLORS['text_light'],
                spaceAfter=10,
                leading=14,
                leftIndent=10
            ),
            'MetricLabel': ParagraphStyle(
                'MetricLabel',
                parent=styles['Normal'],
                fontSize=11,
                textColor=self.COLORS['text_light'],
                fontName='Helvetica-Bold'
            ),
            'MetricValue': ParagraphStyle(
                'MetricValue',
                parent=styles['Normal'],
                fontSize=10,
                textColor=self.COLORS['text_dim'],
                leading=13
            ),
            'Evidence': ParagraphStyle(
                'Evidence',
                parent=styles['Normal'],
                fontSize=9,
                textColor=self.COLORS['text_dim'],
                leading=11,
                leftIndent=5
            ),
            'ScoreDisplay': ParagraphStyle(
                'ScoreDisplay',
                parent=styles['Normal'],
                fontSize=36,
                textColor=self.COLORS['error_red'],
                fontName='Helvetica-Bold',
                alignment=TA_LEFT
            ),
        }

        return custom_styles

    def _draw_score_bar(
        self,
        canvas_obj: canvas.Canvas,
        x: float,
        y: float,
        width: float,
        height: float,
        score: float,
        max_score: float = 10.0
    ) -> None:
        """
        Draw a horizontal score bar with gradient color.

        Args:
            canvas_obj: ReportLab canvas
            x, y: Position (bottom-left corner)
            width, height: Dimensions
            score: Score value
            max_score: Maximum score (default 10.0)
        """
        # Calculate fill width
        fill_width = (score / max_score) * width

        # Determine color based on score
        if score >= 7.0:
            fill_color = self.COLORS['score_high']
        elif score >= 5.0:
            fill_color = self.COLORS['score_mid']
        else:
            fill_color = self.COLORS['score_low']

        # Draw background (empty bar)
        canvas_obj.setFillColor(self.COLORS['card_bg'])
        canvas_obj.rect(x, y, width, height, fill=1, stroke=0)

        # Draw fill (score bar)
        if fill_width > 0:
            canvas_obj.setFillColor(fill_color)
            canvas_obj.rect(x, y, fill_width, height, fill=1, stroke=0)

        # Draw border
        canvas_obj.setStrokeColor(self.COLORS['text_dim'])
        canvas_obj.setLineWidth(0.5)
        canvas_obj.rect(x, y, width, height, fill=0, stroke=1)

    def generate_report(
        self,
        session_data: Dict[str, Any],
        output_path: str
    ) -> str:
        """
        Generate complete PDF report from session data.

        Args:
            session_data: Session data from SessionManager.export_session_data()
            output_path: Path to save PDF file

        Returns:
            Absolute path to generated PDF
        """
        logger.info(f"Generating PDF report: {output_path}")

        # Ensure output directory exists
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Create PDF document
        doc = SimpleDocTemplate(
            str(output_file),
            pagesize=letter,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch,
            leftMargin=0.75*inch,
            rightMargin=0.75*inch
        )

        # Build content
        story = []

        # 1. Header Section
        story.extend(self._build_header(session_data))

        # 2. Core Behavioral Traits
        story.extend(self._build_core_traits(session_data))

        # 3. LLM Agents - Detailed Scores Table
        story.extend(self._build_agent_scores_table(session_data))

        # 4. Aggregate Scores (Learning, Feedback)
        story.extend(self._build_aggregate_scores(session_data))

        # Page break before detailed analysis
        story.append(PageBreak())

        # 5. Detailed Response Analysis
        story.extend(self._build_detailed_analysis(session_data))

        # Build PDF
        doc.build(story)

        logger.info(f"Generated PDF report: {output_file}")
        return str(output_file.absolute())

    def _build_header(self, session_data: Dict[str, Any]) -> List:
        """Build report header section."""
        elements = []

        # Title
        title = Paragraph(
            "Comprehensive Interview Analysis",
            self.styles['Title']
        )
        elements.append(title)

        # Subtitle with candidate name and timestamp
        candidate_name = session_data.get('candidate_name', 'Unknown')
        timestamp = session_data.get('end_time') or session_data.get('start_time', '')

        if timestamp:
            try:
                dt = datetime.fromisoformat(timestamp)
                formatted_time = dt.strftime('%Y-%m-%d %H:%M:%S')
            except:
                formatted_time = timestamp
        else:
            formatted_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        subtitle = Paragraph(
            f"{candidate_name} • Generated: {formatted_time}",
            self.styles['Subtitle']
        )
        elements.append(subtitle)
        elements.append(Spacer(1, 0.2*inch))

        return elements

    def _build_core_traits(self, session_data: Dict[str, Any]) -> List:
        """Build Core Behavioral Traits section."""
        elements = []

        # Section header
        header = Paragraph(
            "Core Behavioral Traits",
            self.styles['SectionHeader']
        )
        elements.append(header)

        # Calculate humility score
        cumulative_scores = session_data.get('cumulative_scores', {})
        humility_factors = [
            'admit_mistake', 'mind_change', 'learner_mindset', 'brag_flag',
            'blame_shift', 'know_it_all', 'feedback_acceptance', 'support_growth'
        ]

        humility_scores = []
        for factor in humility_factors:
            if factor in cumulative_scores:
                score = cumulative_scores[factor].get('average_score', 0)
                humility_scores.append(score)

        humility_avg = round(sum(humility_scores) / len(humility_scores), 1) if humility_scores else 0.0

        # Create card-like box
        card_data = [
            [Paragraph("<b>Humility</b>", self.styles['MetricLabel'])],
            [Paragraph(f"<font size=36 color='#EF5350'>{humility_avg}/10</font>", self.styles['ScoreDisplay'])],
            [Paragraph(
                f"Avg. of: {', '.join([self.FACTOR_NAMES.get(f, f) for f in humility_factors])}.",
                self.styles['MetricValue']
            )]
        ]

        card_table = Table(card_data, colWidths=[6.5*inch])
        card_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), self.COLORS['card_bg']),
            ('TEXTCOLOR', (0, 0), (-1, -1), self.COLORS['text_light']),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 15),
            ('RIGHTPADDING', (0, 0), (-1, -1), 15),
            ('TOPPADDING', (0, 0), (0, 0), 10),
            ('BOTTOMPADDING', (-1, -1), (-1, -1), 15),
            ('ROUNDEDCORNERS', [5, 5, 5, 5]),
        ]))

        elements.append(card_table)
        elements.append(Spacer(1, 0.3*inch))

        return elements

    def _build_agent_scores_table(self, session_data: Dict[str, Any]) -> List:
        """Build LLM Agents - Detailed Scores table."""
        elements = []

        # Section header
        header = Paragraph(
            "LLM Agents — Detailed Scores",
            self.styles['SectionHeader']
        )
        elements.append(header)

        # Collect all factor scores across questions
        factor_scores_map = defaultdict(list)

        for question_data in session_data.get('questions', []):
            for factor_name, score_data in question_data.get('factor_scores', {}).items():
                factor_scores_map[factor_name].append(score_data)

        # Build table data
        table_data = [
            [
                Paragraph("<b>Agent</b>", self.styles['MetricLabel']),
                Paragraph("<b>Score</b>", self.styles['MetricLabel']),
                Paragraph("<b>Evidence</b>", self.styles['MetricLabel'])
            ]
        ]

        # Sort factors for consistent display
        sorted_factors = sorted(factor_scores_map.keys())

        for factor_name in sorted_factors:
            scores = factor_scores_map[factor_name]

            # Calculate average score
            avg_score = sum(s['score'] for s in scores) / len(scores)

            # Get best evidence (from highest scoring question)
            best_score_data = max(scores, key=lambda s: s['score'])
            evidence_text = best_score_data.get('justification', 'No evidence provided')

            # If there are evidence spans, use the first one
            if best_score_data.get('evidence_spans'):
                first_span = best_score_data['evidence_spans'][0]
                evidence_text = f"\"{first_span['text']}\""

            # Truncate evidence if too long
            if len(evidence_text) > 100:
                evidence_text = evidence_text[:97] + "..."

            table_data.append([
                Paragraph(self.FACTOR_NAMES.get(factor_name, factor_name), self.styles['MetricValue']),
                Paragraph(f"<b>{avg_score:.2f}</b>", self.styles['MetricValue']),
                Paragraph(f"• {evidence_text}", self.styles['Evidence'])
            ])

        # Create table
        col_widths = [1.5*inch, 0.8*inch, 4.2*inch]
        scores_table = Table(table_data, colWidths=col_widths, repeatRows=1)

        # Styling
        table_style = [
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), self.COLORS['card_bg']),
            ('TEXTCOLOR', (0, 0), (-1, 0), self.COLORS['text_light']),
            ('ALIGN', (0, 0), (-1, 0), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('TOPPADDING', (0, 0), (-1, 0), 12),

            # Data rows
            ('TEXTCOLOR', (0, 1), (-1, -1), self.COLORS['text_light']),
            ('ALIGN', (0, 1), (1, -1), 'LEFT'),
            ('ALIGN', (2, 1), (2, -1), 'LEFT'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),

            # Grid
            ('GRID', (0, 0), (-1, -1), 0.5, self.COLORS['text_dim']),
            ('BOX', (0, 0), (-1, -1), 1, self.COLORS['text_dim']),
        ]

        # Alternating row colors
        for i in range(1, len(table_data)):
            if i % 2 == 0:
                table_style.append(
                    ('BACKGROUND', (0, i), (-1, i), self.COLORS['darker_bg'])
                )
            else:
                table_style.append(
                    ('BACKGROUND', (0, i), (-1, i), self.COLORS['dark_bg'])
                )

        scores_table.setStyle(TableStyle(table_style))

        elements.append(scores_table)

        # Footer note
        note = Paragraph(
            "Evidence shows short quoted phrases from the candidate supporting the score.",
            self.styles['Evidence']
        )
        elements.append(Spacer(1, 0.1*inch))
        elements.append(note)
        elements.append(Spacer(1, 0.3*inch))

        return elements

    def _build_aggregate_scores(self, session_data: Dict[str, Any]) -> List:
        """Build aggregate scores (Learning, Feedback)."""
        elements = []

        cumulative_scores = session_data.get('cumulative_scores', {})

        # Learning score (avg of LearnerMindset, KnowItAll)
        learning_scores = []
        for factor in ['learner_mindset', 'know_it_all']:
            if factor in cumulative_scores:
                learning_scores.append(cumulative_scores[factor].get('average_score', 0))
        learning_avg = round(sum(learning_scores) / len(learning_scores), 1) if learning_scores else 0.0

        # Feedback score (avg of FeedbackAcceptance, PraiseHandling, ShareCredit)
        feedback_scores = []
        for factor in ['feedback_acceptance', 'praise_handling', 'share_credit']:
            if factor in cumulative_scores:
                feedback_scores.append(cumulative_scores[factor].get('average_score', 0))
        feedback_avg = round(sum(feedback_scores) / len(feedback_scores), 1) if feedback_scores else 0.0

        # Create cards
        card_data = [
            [
                Paragraph("<b>Learning (final)</b>", self.styles['MetricLabel']),
                Paragraph("<b>Feedback (final)</b>", self.styles['MetricLabel'])
            ],
            [
                Paragraph(f"<font size=24 color='#66BB6A'>{learning_avg}/10</font>", self.styles['ScoreDisplay']),
                Paragraph(f"<font size=24 color='#FFA726'>{feedback_avg}/10</font>", self.styles['ScoreDisplay'])
            ],
            [
                Paragraph("Avg. of LearnerMindset, KnowItAll.", self.styles['Evidence']),
                Paragraph("Avg. of FeedbackAcceptance, PraiseHandling, ShareCredit.", self.styles['Evidence'])
            ]
        ]

        card_table = Table(card_data, colWidths=[3.25*inch, 3.25*inch])
        card_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), self.COLORS['card_bg']),
            ('TEXTCOLOR', (0, 0), (-1, -1), self.COLORS['text_light']),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 15),
            ('RIGHTPADDING', (0, 0), (-1, -1), 15),
            ('TOPPADDING', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 15),
            ('GRID', (0, 0), (-1, -1), 0.5, self.COLORS['text_dim']),
        ]))

        elements.append(card_table)
        elements.append(Spacer(1, 0.3*inch))

        return elements

    def _build_detailed_analysis(self, session_data: Dict[str, Any]) -> List:
        """Build detailed question-by-question analysis."""
        elements = []

        # Section header
        header = Paragraph(
            "Detailed Response Analysis",
            self.styles['SectionHeader']
        )
        elements.append(header)

        # Process each question
        questions = session_data.get('questions', [])

        for q_data in questions:
            question_num = q_data.get('question_num', 0) + 1
            question = q_data.get('question', {})
            question_text = question.get('question_text', 'No question text')
            response_text = q_data.get('response_text', 'No response recorded')
            factor_scores = q_data.get('factor_scores', {})

            # Question header
            q_header = Paragraph(
                f"<b>Q{question_num}. {question_text}</b>",
                self.styles['QuestionText']
            )
            elements.append(q_header)

            # Response
            response_para = Paragraph(
                f"<b>Response:</b> {response_text}",
                self.styles['ResponseText']
            )
            elements.append(response_para)
            elements.append(Spacer(1, 0.15*inch))

            # Calculate metrics
            humility_scores = []
            for factor in ['admit_mistake', 'mind_change', 'learner_mindset', 'brag_flag',
                          'blame_shift', 'know_it_all', 'feedback_acceptance', 'support_growth']:
                if factor in factor_scores:
                    humility_scores.append(factor_scores[factor]['score'])

            humility_avg = round(sum(humility_scores) / len(humility_scores), 1) if humility_scores else 0.0

            # Count pronouns (simplified - would need actual parsing)
            i_count = response_text.lower().count(' i ')
            we_count = response_text.lower().count(' we ')

            # Humility metric
            humility_para = Paragraph(
                f"<b>Humility</b><br/>"
                f"<font size=9>Computed as avg of 8 agents: AdmitMistake, MindChange, LearnerMindset, BragFlag, BlameShift, "
                f"KnowItAll, FeedbackAcceptance, SupportGrowth. Parser notes: Pronouns — I:{i_count}, We:{we_count}</font>",
                self.styles['MetricValue']
            )

            humility_score_para = Paragraph(
                f"<font size=12><b>{humility_avg}/10</b></font>",
                self.styles['MetricLabel']
            )

            # Learning metric
            learning_scores = []
            has_learning = False
            for factor in ['learner_mindset', 'know_it_all']:
                if factor in factor_scores:
                    learning_scores.append(factor_scores[factor]['score'])
                    has_learning = True

            learning_avg = round(sum(learning_scores) / len(learning_scores), 1) if learning_scores else 0.0

            learning_text = "Growth/learning terms mentioned" if has_learning else "No strong indicators of a learning mindset found"
            learning_para = Paragraph(
                f"<b>Learning</b><br/><font size=9>{learning_text}</font>",
                self.styles['MetricValue']
            )

            learning_score_para = Paragraph(
                f"<font size=12><b>{learning_avg}/10</b></font>",
                self.styles['MetricLabel']
            )

            # Feedback metric
            feedback_para = Paragraph(
                f"<b>Feedback</b><br/>"
                f"<font size=9>Quantify the outcome (e.g., 'reduced cycle time by 30%' or '+3 pts CSAT'). "
                f"Acknowledge collaboration briefly (e.g., 'with support from X'). Add one line "
                f"on alignment with stakeholders and expectations.</font>",
                self.styles['MetricValue']
            )

            # Create metrics table
            metrics_data = [
                [humility_para, humility_score_para],
                [learning_para, learning_score_para],
                [feedback_para, ""]
            ]

            metrics_table = Table(metrics_data, colWidths=[5.5*inch, 1.0*inch])
            metrics_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), self.COLORS['card_bg']),
                ('TEXTCOLOR', (0, 0), (-1, -1), self.COLORS['text_light']),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 12),
                ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                ('TOPPADDING', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 0.5, self.COLORS['text_dim']),
            ]))

            elements.append(metrics_table)
            elements.append(Spacer(1, 0.3*inch))

        return elements

    def __repr__(self) -> str:
        """String representation."""
        return "ReportGenerator(format=PDF, style=professional)"
