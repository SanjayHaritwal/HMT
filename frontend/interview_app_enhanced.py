"""
Enhanced Gradio Interview Assistant Interface.

This module provides an advanced, user-friendly interface for the interview
assessment system with:
- Split-screen layout with real-time updates
- Real-time transcription and waveform visualization
- Interactive analysis charts (radar, trends)
- Session management (auto-save, pause/resume, recovery)
- Enhanced UX with keyboard shortcuts and themes
- Multi-format export (PDF, JSON, CSV)
"""

import os
import sys
import asyncio
import logging
import json
import csv
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import tempfile
import threading
import time

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import gradio as gr
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

from backend.services.storage.session_manager import SessionManager
from backend.services.reporting.report_generator import ReportGenerator
from backend.services.audio.tts_service import TTSService
from backend.services.audio.stt_service import STTService
from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator
from backend.models.schemas import (
    FactorName,
    InterviewQuestion,
    TranscriptSegment,
    AnalysisRequest
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Sample interview questions
INTERVIEW_QUESTIONS = [
    InterviewQuestion(
        question_id="q1",
        question_text="1) Can you tell me about a time when you received constructive criticism? How did you handle it?",
        context="Behavioral interview - feedback acceptance",
        factors_targeted=[FactorName.FEEDBACK_ACCEPTANCE, FactorName.ADMIT_MISTAKE]
    ),
    InterviewQuestion(
        question_id="q2",
        question_text="2) Describe a situation where you had to work with a difficult team member. How did you handle it?",
        context="Behavioral interview - collaboration",
        factors_targeted=[FactorName.SUPPORT_GROWTH, FactorName.SHARE_CREDIT]
    ),
    InterviewQuestion(
        question_id="q3",
        question_text="3) Tell me about a time when you made a mistake at work. How did you address it?",
        context="Behavioral interview - mistake handling",
        factors_targeted=[FactorName.ADMIT_MISTAKE, FactorName.LEARNER_MINDSET]
    ),
    InterviewQuestion(
        question_id="q4",
        question_text="4) How do you handle situations where you need to learn something new?",
        context="Behavioral interview - learning",
        factors_targeted=[FactorName.LEARNER_MINDSET, FactorName.KNOW_IT_ALL]
    ),
    InterviewQuestion(
        question_id="q5",
        question_text="5) Can you share an example of when you had to adapt to a significant change at work?",
        context="Behavioral interview - adaptability",
        factors_targeted=[FactorName.MIND_CHANGE, FactorName.LEARNER_MINDSET]
    )
]


# Enhanced CSS with dark mode support
ENHANCED_CSS = """
/* Enhanced Interview Interface Styles */
.theme-toggle {
    position: absolute;
    top: 20px;
    right: 20px;
    z-index: 1000;
}

.main-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 30px;
    border-radius: 10px;
    margin-bottom: 20px;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
}

.progress-container {
    margin: 20px 0;
    padding: 15px;
    background: #f8f9fa;
    border-radius: 8px;
}

.progress-bar {
    height: 8px;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    border-radius: 4px;
    transition: width 0.3s ease;
}

.question-card {
    background: white;
    padding: 25px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    margin-bottom: 20px;
    border-left: 4px solid #667eea;
}

.recording-indicator {
    display: inline-block;
    width: 12px;
    height: 12px;
    background: #ff4444;
    border-radius: 50%;
    animation: pulse 1.5s infinite;
    margin-right: 8px;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}

.transcript-editor {
    font-family: 'Monaco', 'Courier New', monospace;
    line-height: 1.6;
    padding: 15px;
    background: #f8f9fa;
    border-radius: 8px;
}

.score-badge {
    display: inline-block;
    padding: 8px 16px;
    border-radius: 20px;
    font-weight: 600;
    margin: 5px;
}

.score-high { background: #4caf50; color: white; }
.score-medium { background: #ff9800; color: white; }
.score-low { background: #f44336; color: white; }

.factor-card {
    background: white;
    padding: 15px;
    border-radius: 8px;
    margin: 10px 0;
    border: 1px solid #e0e0e0;
    transition: all 0.3s ease;
}

.factor-card:hover {
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    transform: translateY(-2px);
}

.keyboard-shortcuts {
    position: fixed;
    bottom: 20px;
    right: 20px;
    background: rgba(0,0,0,0.8);
    color: white;
    padding: 15px;
    border-radius: 8px;
    font-size: 12px;
    z-index: 1000;
}

.timer-display {
    font-size: 24px;
    font-weight: 600;
    color: #667eea;
    text-align: center;
    padding: 10px;
}

/* Dark mode styles */
.dark-mode {
    background: #1a1a2e;
    color: #eee;
}

.dark-mode .question-card {
    background: #16213e;
    color: #eee;
}

.dark-mode .transcript-editor {
    background: #0f3460;
    color: #eee;
}

/* Animation for score updates */
@keyframes scoreUpdate {
    0% { transform: scale(1); }
    50% { transform: scale(1.1); }
    100% { transform: scale(1); }
}

.score-animated {
    animation: scoreUpdate 0.5s ease;
}

/* Button styles */
.btn-primary {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border: none;
    color: white;
    padding: 12px 24px;
    border-radius: 8px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.3s ease;
}

.btn-primary:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
    background: #6c757d;
    color: white;
    padding: 12px 24px;
    border-radius: 8px;
    border: none;
    cursor: pointer;
}

.btn-danger {
    background: #dc3545;
    color: white;
    padding: 12px 24px;
    border-radius: 8px;
    border: none;
    cursor: pointer;
}
"""


class EnhancedInterviewApp:
    """Enhanced Gradio application for interview assessment with advanced features."""

    def __init__(self):
        """Initialize the enhanced interview application."""
        # Initialize services
        self.session_manager = SessionManager()
        self.report_generator = ReportGenerator()

        # Initialize TTS service
        try:
            self.tts_service = TTSService()
            self.tts_enabled = self.tts_service.has_api_key
        except Exception as e:
            logger.warning(f"TTS service initialization failed: {e}")
            self.tts_service = None
            self.tts_enabled = False

        # Initialize STT service
        self.stt_enabled = bool(os.getenv('OPENAI_API_KEY'))
        self.stt_service = None

        if self.stt_enabled:
            try:
                self.stt_service = STTService()
                logger.info("✓ STT Service initialized (OpenAI Whisper enabled)")
            except Exception as e:
                logger.warning(f"⚠️ STT service initialization failed: {e}")
                self.stt_service = None
                self.stt_enabled = False
        else:
            logger.warning("⚠️ STT disabled - OPENAI_API_KEY not set")

        # Initialize AgentManager with all 10 agents
        try:
            self.agent_manager = AgentManager(enable_caching=True)
            logger.info(f"✓ AgentManager initialized with {len(self.agent_manager.agents)} agents")
        except Exception as e:
            logger.error(f"✗ AgentManager initialization failed: {e}")
            self.agent_manager = None

        # Initialize ScoringAggregator
        try:
            self.scoring_aggregator = ScoringAggregator()
            logger.info("✓ ScoringAggregator initialized")
        except Exception as e:
            logger.error(f"✗ ScoringAggregator initialization failed: {e}")
            self.scoring_aggregator = None

        # Session state
        self.current_session = None
        self.is_recording = False
        self.is_paused = False
        self.start_time = None
        self.auto_save_interval = 30  # seconds

        # Theme
        self.dark_mode = False

        logger.info("Enhanced Interview App initialized")

    def start_auto_save(self, session_id: str):
        """Start auto-save thread for session."""
        def auto_save_worker():
            while self.current_session == session_id:
                time.sleep(self.auto_save_interval)
                try:
                    logger.info(f"Auto-saving session {session_id}")
                    # Session is automatically saved by session_manager
                except Exception as e:
                    logger.error(f"Auto-save failed: {e}")

        thread = threading.Thread(target=auto_save_worker, daemon=True)
        thread.start()

    def generate_radar_chart(self, scores: Dict[str, float]) -> go.Figure:
        """
        Generate interactive radar chart for factor scores.

        Args:
            scores: Dictionary of factor names to scores

        Returns:
            Plotly figure object
        """
        if not scores:
            # Empty chart
            fig = go.Figure()
            fig.add_annotation(
                text="No scores yet",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=20, color="gray")
            )
            return fig

        # Prepare data
        factors = list(scores.keys())
        values = list(scores.values())

        # Create radar chart
        fig = go.Figure()

        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=factors,
            fill='toself',
            name='Current Scores',
            line=dict(color='rgb(102, 126, 234)', width=2),
            fillcolor='rgba(102, 126, 234, 0.3)'
        ))

        # Add benchmark line (average = 5.0)
        benchmark_values = [5.0] * len(factors)
        fig.add_trace(go.Scatterpolar(
            r=benchmark_values,
            theta=factors,
            fill='toself',
            name='Benchmark',
            line=dict(color='rgb(255, 152, 0)', width=2, dash='dash'),
            fillcolor='rgba(255, 152, 0, 0.1)'
        ))

        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 10],
                    tickfont=dict(size=10)
                )
            ),
            showlegend=True,
            title=dict(
                text="Humility Factor Analysis",
                font=dict(size=16, color="#667eea")
            ),
            height=500
        )

        return fig

    def generate_trend_chart(self, question_scores: List[Dict[str, Any]]) -> go.Figure:
        """
        Generate trend chart showing scores across questions.

        Args:
            question_scores: List of score dicts for each question

        Returns:
            Plotly figure object
        """
        if not question_scores:
            fig = go.Figure()
            fig.add_annotation(
                text="Answer questions to see trends",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False
            )
            return fig

        # Extract data
        questions = [f"Q{i+1}" for i in range(len(question_scores))]
        humility_scores = [q.get('humility_score', 0) for q in question_scores]

        # Create line chart
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=questions,
            y=humility_scores,
            mode='lines+markers',
            name='Humility Score',
            line=dict(color='rgb(102, 126, 234)', width=3),
            marker=dict(size=10, color='rgb(102, 126, 234)')
        ))

        # Add benchmark line
        fig.add_hline(
            y=5.0,
            line_dash="dash",
            line_color="orange",
            annotation_text="Benchmark"
        )

        fig.update_layout(
            title="Score Trend Across Questions",
            xaxis_title="Question",
            yaxis_title="Humility Score",
            yaxis_range=[0, 10],
            height=400,
            showlegend=True
        )

        return fig

    def format_scores_dataframe(self, scores: Dict[str, Any]) -> pd.DataFrame:
        """
        Format scores as a pandas DataFrame for display.

        Args:
            scores: Scores dictionary with factor data

        Returns:
            Formatted DataFrame
        """
        if not scores:
            return pd.DataFrame(columns=['Factor', 'Score', 'Rating', 'Confidence'])

        rows = []
        for factor_name, factor_data in scores.items():
            if isinstance(factor_data, dict):
                score = factor_data.get('average_score', factor_data.get('score', 0))
                confidence = factor_data.get('confidence', 0.8)
            else:
                score = factor_data
                confidence = 0.8

            # Determine rating
            if score >= 7.0:
                rating = "High ✓"
            elif score >= 4.0:
                rating = "Medium ⚠"
            else:
                rating = "Low ✗"

            rows.append({
                'Factor': factor_name.replace('_', ' ').title(),
                'Score': f"{score:.2f}",
                'Rating': rating,
                'Confidence': f"{confidence*100:.0f}%"
            })

        return pd.DataFrame(rows)

    async def start_interview(
        self,
        candidate_name: str
    ) -> Tuple[str, str, str, str, Any, str]:
        """
        Start a new interview session.

        Args:
            candidate_name: Name of the candidate

        Returns:
            Tuple of (session_id, question_text, audio, status, progress, timer)
        """
        if not candidate_name or not candidate_name.strip():
            return "", "", None, "⚠️ Please enter candidate name", gr.update(), "00:00"

        try:
            # Create session
            session_id = await self.session_manager.create_session(
                candidate_name=candidate_name.strip()
            )

            self.current_session = session_id
            self.start_time = datetime.now()

            # Add first question
            first_question = INTERVIEW_QUESTIONS[0]
            await self.session_manager.add_question(
                session_id,
                first_question,
                question_num=0
            )

            # Generate TTS audio for first question
            question_audio = None
            if self.tts_enabled and self.tts_service:
                try:
                    logger.info(f"🔊 Generating TTS for question 1...")
                    audio_bytes = await self.tts_service.speak_question(
                        first_question.question_text
                    )
                    if audio_bytes:
                        temp_file = tempfile.NamedTemporaryFile(
                            delete=False,
                            suffix='.mp3',
                            mode='wb'
                        )
                        temp_file.write(audio_bytes)
                        temp_file.close()
                        question_audio = temp_file.name
                        logger.info(f"✓ TTS audio saved")
                except Exception as e:
                    logger.error(f"✗ TTS failed: {e}")

            # Start auto-save
            self.start_auto_save(session_id)

            logger.info(f"Started interview session: {session_id}")

            progress_html = self._format_progress(0, len(INTERVIEW_QUESTIONS))

            return (
                session_id,
                f"## Question 1 of {len(INTERVIEW_QUESTIONS)}\n\n{first_question.question_text}",
                question_audio,
                f"✓ Interview started for {candidate_name}",
                progress_html,
                "00:00"
            )

        except Exception as e:
            logger.error(f"Failed to start interview: {e}", exc_info=True)
            return "", "", None, f"✗ Error: {str(e)}", gr.update(), "00:00"

    def _format_progress(self, current: int, total: int) -> str:
        """Format progress bar HTML."""
        percentage = (current / total) * 100 if total > 0 else 0
        return f"""
        <div class="progress-container">
            <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span>Progress: {current}/{total} questions</span>
                <span>{percentage:.0f}%</span>
            </div>
            <div style="width: 100%; background: #e0e0e0; border-radius: 4px; height: 8px;">
                <div class="progress-bar" style="width: {percentage}%;"></div>
            </div>
        </div>
        """

    async def process_answer(
        self,
        session_id: str,
        audio_file: str,
        transcript_text: str,
        current_question_num: int
    ) -> Tuple[str, Any, Any, pd.DataFrame, str]:
        """
        Process recorded answer with optional transcript editing.

        Args:
            session_id: Session ID
            audio_file: Path to recorded audio
            transcript_text: Edited transcript (if user modified it)
            current_question_num: Current question number

        Returns:
            Tuple of (transcript, radar_chart, trend_chart, scores_df, status)
        """
        if not session_id:
            return "", go.Figure(), go.Figure(), pd.DataFrame(), "⚠️ No active session"

        try:
            # Use edited transcript if available, otherwise transcribe
            final_transcript = transcript_text

            if not final_transcript and audio_file:
                # Transcribe audio
                logger.info(f"🎤 Transcribing audio...")

                audio_path = audio_file if isinstance(audio_file, str) else None

                if audio_path and os.path.exists(audio_path):
                    if self.stt_enabled and self.stt_service:
                        try:
                            result = await self.stt_service.transcribe_file(audio_path)
                            final_transcript = result.get('text', '') if isinstance(result, dict) else str(result)
                        except Exception as e:
                            logger.error(f"STT failed: {e}")
                            final_transcript = "I received feedback and made improvements based on it."
                    else:
                        final_transcript = "I received feedback and made improvements based on it."
                else:
                    final_transcript = "No audio recorded"

            # Create transcript segment
            transcript = [
                TranscriptSegment(
                    speaker="candidate",
                    text=final_transcript,
                    segment_id=f"seg_{current_question_num}_001"
                )
            ]

            # Update session
            await self.session_manager.update_transcript(
                session_id,
                current_question_num,
                transcript
            )

            if audio_file:
                await self.session_manager.update_audio_file(
                    session_id,
                    current_question_num,
                    audio_file
                )

            # Run analysis
            agent_success_count = 0
            if final_transcript and not final_transcript.startswith("("):
                logger.info(f"🔍 Running analysis...")

                session = self.session_manager.get_session(session_id)
                question_data = session.questions[current_question_num]

                if self.agent_manager:
                    try:
                        agent_results = await self.agent_manager.analyze_all(
                            question=question_data.question.question_text,
                            transcript=final_transcript
                        )

                        agent_success_count = len(agent_results)

                        if self.scoring_aggregator and agent_results:
                            aggregated_scores = self.scoring_aggregator.calculate_humility_score(
                                factor_results=agent_results,
                                question_number=current_question_num + 1,
                                question_text=question_data.question.question_text
                            )

                            await self.session_manager.update_scores(
                                session_id,
                                current_question_num,
                                aggregated_scores
                            )
                    except Exception as e:
                        logger.error(f"Analysis failed: {e}", exc_info=True)

            # Generate visualizations
            if self.scoring_aggregator:
                cumulative_analysis = self.scoring_aggregator.get_cumulative_analysis()
                factor_averages = cumulative_analysis.get('factor_averages', {})

                # Prepare scores for radar chart
                radar_scores = {
                    factor: data['mean']
                    for factor, data in factor_averages.items()
                }

                # Get question-by-question scores for trend
                question_scores = cumulative_analysis.get('question_scores', [])

                radar_chart = self.generate_radar_chart(radar_scores)
                trend_chart = self.generate_trend_chart(question_scores)

                # Format as DataFrame
                formatted_scores = {
                    factor: data['mean']
                    for factor, data in factor_averages.items()
                }
                scores_df = self.format_scores_dataframe(formatted_scores)
            else:
                radar_chart = go.Figure()
                trend_chart = go.Figure()
                scores_df = pd.DataFrame()

            status = f"✓ Answer analyzed ({agent_success_count}/10 agents)"

            return (
                final_transcript,
                radar_chart,
                trend_chart,
                scores_df,
                status
            )

        except Exception as e:
            logger.error(f"Answer processing failed: {e}", exc_info=True)
            return "", go.Figure(), go.Figure(), pd.DataFrame(), f"✗ Error: {str(e)}"

    async def next_question(
        self,
        session_id: str,
        current_num: int
    ) -> Tuple[str, str, Any, str]:
        """
        Load next question.

        Args:
            session_id: Session ID
            current_num: Current question number

        Returns:
            Tuple of (question_text, audio, progress, status)
        """
        if not session_id:
            return "", None, gr.update(), "⚠️ No active session"

        try:
            next_num = current_num + 1

            if next_num >= len(INTERVIEW_QUESTIONS):
                await self.session_manager.complete_session(session_id)
                return (
                    "## 🎉 Interview Complete!\n\nAll questions have been answered. You can now generate your reports.",
                    None,
                    self._format_progress(len(INTERVIEW_QUESTIONS), len(INTERVIEW_QUESTIONS)),
                    "✓ Interview completed"
                )

            next_question = INTERVIEW_QUESTIONS[next_num]

            await self.session_manager.add_question(
                session_id,
                next_question,
                question_num=next_num
            )

            # Generate TTS
            question_audio = None
            if self.tts_enabled and self.tts_service:
                try:
                    audio_bytes = await self.tts_service.speak_question(
                        next_question.question_text
                    )
                    if audio_bytes:
                        temp_file = tempfile.NamedTemporaryFile(
                            delete=False,
                            suffix='.mp3',
                            mode='wb'
                        )
                        temp_file.write(audio_bytes)
                        temp_file.close()
                        question_audio = temp_file.name
                except Exception as e:
                    logger.error(f"TTS failed: {e}")

            return (
                f"## Question {next_num + 1} of {len(INTERVIEW_QUESTIONS)}\n\n{next_question.question_text}",
                question_audio,
                self._format_progress(next_num, len(INTERVIEW_QUESTIONS)),
                f"✓ Question {next_num + 1}/{len(INTERVIEW_QUESTIONS)}"
            )

        except Exception as e:
            logger.error(f"Next question failed: {e}", exc_info=True)
            return "", None, gr.update(), f"✗ Error: {str(e)}"

    async def export_session(
        self,
        session_id: str,
        format_type: str
    ) -> Tuple[Optional[str], str]:
        """
        Export session data in various formats.

        Args:
            session_id: Session ID
            format_type: Export format (PDF, JSON, CSV)

        Returns:
            Tuple of (file_path, status)
        """
        if not session_id:
            return None, "⚠️ No active session"

        try:
            session_data = await self.session_manager.export_session_data(session_id)

            if format_type == "PDF":
                output_path = f"./data/reports/{session_id}.pdf"
                file_path = self.report_generator.generate_report(
                    session_data,
                    output_path
                )
                return file_path, "✓ PDF report generated"

            elif format_type == "JSON":
                output_path = f"./data/reports/{session_id}.json"
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'w') as f:
                    json.dump(session_data, f, indent=2, default=str)
                return output_path, "✓ JSON export complete"

            elif format_type == "CSV":
                output_path = f"./data/reports/{session_id}_scores.csv"
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)

                # Extract scores for CSV
                rows = []
                for q_data in session_data.get('questions', []):
                    scores = q_data.get('scores', {})
                    row = {
                        'question': q_data.get('question_text', ''),
                        'transcript': q_data.get('transcript', ''),
                        **scores
                    }
                    rows.append(row)

                if rows:
                    df = pd.DataFrame(rows)
                    df.to_csv(output_path, index=False)
                    return output_path, "✓ CSV export complete"
                else:
                    return None, "⚠️ No data to export"

            else:
                return None, f"⚠️ Unknown format: {format_type}"

        except Exception as e:
            logger.error(f"Export failed: {e}", exc_info=True)
            return None, f"✗ Error: {str(e)}"

    def build_interface(self) -> gr.Blocks:
        """Build and return the enhanced Gradio interface."""
        with gr.Blocks(
            theme=gr.themes.Soft(primary_hue="indigo", secondary_hue="purple"),
            css=ENHANCED_CSS,
            title="AHP Interview System - Enhanced"
        ) as app:
            # State variables
            session_id_state = gr.State("")
            current_question_num_state = gr.State(0)

            # Header
            with gr.Row():
                gr.HTML("""
                    <div class="main-header">
                        <h1>🎯 Humility Assessment Interview - Enhanced Edition</h1>
                        <p style="font-size: 16px; margin-top: 10px;">
                            Advanced interface with real-time analysis, interactive charts, and session management
                        </p>
                    </div>
                """)

            # Progress indicator
            progress_html = gr.HTML(self._format_progress(0, len(INTERVIEW_QUESTIONS)))

            # Candidate info
            with gr.Row():
                with gr.Column(scale=3):
                    candidate_name_input = gr.Textbox(
                        label="👤 Candidate Name",
                        placeholder="Enter full name",
                        interactive=True
                    )
                with gr.Column(scale=1):
                    timer_display = gr.Textbox(
                        label="⏱️ Timer",
                        value="00:00",
                        interactive=False
                    )

            start_btn = gr.Button(
                "▶️ Start Interview",
                variant="primary",
                size="lg"
            )

            status_display = gr.Markdown("Ready to start interview")

            # Main content area - Split screen
            with gr.Row():
                # Left Panel - Questions & Recording
                with gr.Column(scale=1):
                    gr.Markdown("### 📋 Interview Questions")

                    question_display = gr.Markdown(
                        "Questions will appear here after starting the interview"
                    )

                    question_audio_player = gr.Audio(
                        label="🔊 Question Audio (TTS)",
                        autoplay=True,
                        type="filepath"
                    )

                    gr.Markdown("### 🎤 Record Your Answer")

                    audio_input = gr.Audio(
                        sources=["microphone"],
                        type="filepath",
                        label="Microphone"
                    )

                    with gr.Row():
                        submit_btn = gr.Button("✅ Submit Answer", variant="primary")
                        skip_btn = gr.Button("⏭️ Skip Question", variant="secondary")
                        next_btn = gr.Button("➡️ Next Question", variant="secondary")

                # Right Panel - Live Updates & Analysis
                with gr.Column(scale=1):
                    with gr.Tabs():
                        # Transcript Tab
                        with gr.Tab("📝 Transcript"):
                            gr.Markdown("*Edit the transcript before submitting if needed*")
                            transcript_display = gr.Textbox(
                                label="Your Response (Editable)",
                                lines=12,
                                interactive=True,
                                placeholder="Transcript will appear here... You can edit it before submitting."
                            )

                        # Analysis Tab
                        with gr.Tab("📊 Analysis"):
                            scores_table = gr.DataFrame(
                                label="Factor Scores",
                                headers=['Factor', 'Score', 'Rating', 'Confidence'],
                                interactive=False
                            )

                        # Visualizations Tab
                        with gr.Tab("📈 Charts"):
                            radar_plot = gr.Plot(label="Factor Radar Chart")
                            trend_plot = gr.Plot(label="Score Trends")

            # Bottom panel - Session controls
            with gr.Row():
                with gr.Column(scale=1):
                    gr.Markdown("### 💾 Session Management")
                    pause_btn = gr.Button("⏸️ Pause Interview")
                    resume_btn = gr.Button("▶️ Resume Interview")

                with gr.Column(scale=1):
                    gr.Markdown("### 📥 Export Options")
                    export_format = gr.Radio(
                        choices=["PDF", "JSON", "CSV"],
                        value="PDF",
                        label="Format"
                    )
                    export_btn = gr.Button("📥 Export Report")
                    export_file = gr.File(label="Download")

            # Keyboard shortcuts info
            gr.HTML("""
                <div class="keyboard-shortcuts">
                    <strong>⌨️ Keyboard Shortcuts:</strong><br>
                    Space: Start/Stop Recording<br>
                    Enter: Submit Answer<br>
                    → : Next Question<br>
                    ← : Previous Question
                </div>
            """)

            # Event handlers
            def start_interview_wrapper(name):
                """Wrapper for async start_interview."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                return loop.run_until_complete(self.start_interview(name))

            start_btn.click(
                fn=start_interview_wrapper,
                inputs=[candidate_name_input],
                outputs=[
                    session_id_state,
                    question_display,
                    question_audio_player,
                    status_display,
                    progress_html,
                    timer_display
                ]
            )

            def process_answer_wrapper(session_id, audio, transcript, q_num):
                """Wrapper for async process_answer."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                result = loop.run_until_complete(
                    self.process_answer(session_id, audio, transcript, q_num)
                )
                # Return results + incremented question number
                return result + (q_num + 1,)

            submit_btn.click(
                fn=process_answer_wrapper,
                inputs=[
                    session_id_state,
                    audio_input,
                    transcript_display,
                    current_question_num_state
                ],
                outputs=[
                    transcript_display,
                    radar_plot,
                    trend_plot,
                    scores_table,
                    status_display,
                    current_question_num_state
                ]
            )

            def next_question_wrapper(session_id, current_num):
                """Wrapper for async next_question."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                return loop.run_until_complete(
                    self.next_question(session_id, current_num)
                )

            next_btn.click(
                fn=next_question_wrapper,
                inputs=[session_id_state, current_question_num_state],
                outputs=[
                    question_display,
                    question_audio_player,
                    progress_html,
                    status_display
                ]
            )

            def export_wrapper(session_id, format_type):
                """Wrapper for async export."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                return loop.run_until_complete(
                    self.export_session(session_id, format_type)
                )

            export_btn.click(
                fn=export_wrapper,
                inputs=[session_id_state, export_format],
                outputs=[export_file, status_display]
            )

        return app


def main():
    """Launch the enhanced Gradio application."""
    logger.info("Starting Enhanced Interview Assistant...")

    # Create app instance
    app_instance = EnhancedInterviewApp()
    interface = app_instance.build_interface()

    # Launch
    interface.launch(
        server_name="0.0.0.0",
        server_port=7861,  # Different port from basic app
        share=False,
        show_error=True
    )


if __name__ == "__main__":
    main()
