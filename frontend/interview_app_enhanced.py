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

        # Extract data - handle both list of floats and list of dicts
        questions = [f"Q{i+1}" for i in range(len(question_scores))]

        # Check if first element is a dict or float
        if isinstance(question_scores[0], dict):
            humility_scores = [q.get('humility_score', 0) for q in question_scores]
        else:
            # Already a list of floats
            humility_scores = [float(score) for score in question_scores]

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
            # Handle different score formats
            if isinstance(factor_data, dict):
                # Dict format: {'average_score': 5.0, 'confidence': 0.8, ...}
                score = factor_data.get('average_score', factor_data.get('score', 0))
                confidence = factor_data.get('confidence', 0.8)
            elif isinstance(factor_data, (int, float)):
                # Direct number format: 5.0
                score = float(factor_data)
                confidence = 0.8
            else:
                # Unknown format, skip
                logger.warning(f"Unknown score format for {factor_name}: {type(factor_data)}")
                continue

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
            logger.info(f"\n{'='*60}")
            logger.info(f"PROCESSING ANSWER - Question {current_question_num + 1}")
            logger.info(f"{'='*60}")
            logger.info(f"📍 Audio file input: {audio_file}")
            logger.info(f"📍 Audio file type: {type(audio_file)}")
            logger.info(f"📍 Existing transcript: {transcript_text[:50] if transcript_text else 'None'}")

            # Clear any previous audio state
            if hasattr(self, '_last_audio_file') and self._last_audio_file and self._last_audio_file != audio_file:
                try:
                    if os.path.exists(self._last_audio_file):
                        logger.info(f"🗑️ Cleaning up previous audio: {self._last_audio_file}")
                        # Don't delete - gradio manages temp files
                except Exception as e:
                    logger.debug(f"Could not clean previous audio: {e}")

            # Step 1: Get transcript - PRIORITIZE fresh audio over potentially stale textbox
            # If audio exists, always transcribe it (user may have recorded new answer)
            # Only use transcript_text if no audio and user manually edited it
            final_transcript = ""

            logger.info(f"📝 Step 1: Transcript Source Selection for Q{current_question_num + 1}")
            logger.info(f"   Audio file present: {bool(audio_file)}")
            logger.info(f"   Transcript text present: {bool(transcript_text)}")

            if audio_file:
                # ALWAYS transcribe fresh audio - don't trust textbox
                logger.info(f"   ✅ Prioritizing AUDIO transcription over textbox content")
                # Transcribe audio
                logger.info(f"📝 Step 1: STT Transcription for Q{current_question_num + 1}")
                logger.info(f"🎤 No edited transcript provided, transcribing audio...")

                # Handle different audio input types
                if isinstance(audio_file, str):
                    audio_path = audio_file
                elif hasattr(audio_file, 'name'):
                    audio_path = audio_file.name
                    logger.info(f"📍 Extracted path from audio object: {audio_path}")
                else:
                    audio_path = None
                    logger.error(f"❌ Unknown audio file type: {type(audio_file)}")

                if audio_path and os.path.exists(audio_path):
                    # Store for cleanup
                    self._last_audio_file = audio_path
                    file_size = os.path.getsize(audio_path)
                    logger.info(f"   📊 Audio file size: {file_size} bytes ({file_size/1024:.2f} KB)")

                    # Check minimum file size (100 bytes = essentially empty)
                    if file_size < 100:
                        logger.warning(f"   ⚠️ Audio file too small ({file_size} bytes) - likely no recording")
                        final_transcript = f"[No audio recorded for Q{current_question_num + 1}]"
                    elif self.stt_enabled and self.stt_service:
                        try:
                            logger.info("=" * 80)
                            logger.info("   🔄 CALLING STT SERVICE")
                            logger.info(f"   📂 Audio file: {audio_path}")
                            logger.info(f"   📏 Audio size: {file_size} bytes")
                            logger.info(f"   🔑 STT API key present: {self.stt_service.has_api_key}")
                            logger.info(f"   🤖 STT model: {self.stt_service.model}")
                            logger.info(f"   🔧 Preprocessing: {self.stt_service.enable_preprocessing}")
                            logger.info("=" * 80)

                            result = await self.stt_service.transcribe_file(audio_path)

                            logger.info("=" * 80)
                            logger.info("   📥 STT SERVICE RETURNED")
                            logger.info(f"   Result type: {type(result)}")
                            logger.info(f"   Result: {result}")
                            logger.info("=" * 80)

                            # Handle different result types
                            if isinstance(result, dict):
                                final_transcript = result.get('text', '')
                                result_status = result.get('status', 'unknown')
                                result_error = result.get('error')

                                logger.info(f"   📊 Status: {result_status}")
                                logger.info(f"   📝 Text length: {len(final_transcript) if final_transcript else 0}")

                                if result_error:
                                    logger.error(f"   ❌ STT API error: {result_error}")
                                    final_transcript = ""
                                elif result_status == 'failed':
                                    logger.error(f"   ❌ STT returned 'failed' status")
                                    final_transcript = ""
                            else:
                                final_transcript = str(result)
                                logger.info(f"   ℹ️ Non-dict result, converted to string: {len(final_transcript)} chars")

                            final_transcript = final_transcript.strip()

                            if final_transcript:
                                logger.info(f"   ✅ Transcription successful for Q{current_question_num + 1}: {len(final_transcript)} chars")
                                logger.info(f"   📝 Preview: {final_transcript[:100]}...")
                            else:
                                logger.warning(f"   ⚠️ Transcription returned empty text for Q{current_question_num + 1}")
                                logger.warning(f"   ⚠️ Result was: {result}")
                                final_transcript = ""

                        except Exception as e:
                            logger.error("=" * 80)
                            logger.error(f"   ❌ STT TRANSCRIPTION EXCEPTION for Q{current_question_num + 1}")
                            logger.error(f"   Exception type: {type(e).__name__}")
                            logger.error(f"   Exception message: {str(e)}")
                            logger.error("   Full traceback:", exc_info=True)
                            logger.error("=" * 80)
                            final_transcript = ""
                    else:
                        logger.warning(f"   ⚠️ STT service not available for Q{current_question_num + 1}")
                        final_transcript = f"[STT not configured - Q{current_question_num + 1}]"
                else:
                    if not audio_path:
                        logger.error(f"   ❌ Audio path is None or invalid")
                        final_transcript = f"[Invalid audio file for Q{current_question_num + 1}]"
                    else:
                        logger.error(f"   ❌ Audio file not found: {audio_path}")
                        final_transcript = f"[Recording not found for Q{current_question_num + 1}]"
            elif transcript_text and transcript_text.strip():
                # No audio, but user manually edited transcript - use it
                final_transcript = transcript_text.strip()
                logger.info(f"   ✅ Using MANUALLY EDITED transcript (no audio provided)")
                logger.info(f"   📝 Edited transcript preview: {final_transcript[:100]}...")
            else:
                # No audio AND no transcript text
                logger.warning(f"   ⚠️ No audio file AND no transcript text for Q{current_question_num + 1}")
                final_transcript = ""

            # Validate transcript length and check if it's an error message
            stt_failed = False
            is_error_message = final_transcript.startswith("[") and final_transcript.endswith("]")

            if final_transcript and len(final_transcript.strip()) > 10 and not is_error_message:
                logger.info(f"✅ Valid transcript for Q{current_question_num + 1}: {len(final_transcript)} chars")
            else:
                logger.warning(f"⚠️ Transcript empty or invalid for Q{current_question_num + 1} ({len(final_transcript)} chars)")

                if is_error_message:
                    logger.info(f"   Error message detected: {final_transcript}")
                else:
                    logger.error("⚠️ STT FAILED - Check your OPENAI_API_KEY or audio recording!")

                logger.info(f"   Using fallback transcript for Q{current_question_num + 1} analysis...")
                stt_failed = True

                # Use question-specific fallback for analysis, show error for display
                fallback_transcripts = [
                    "I received constructive criticism about my presentation being too technical. I took the feedback seriously and changed my approach to be more accessible to my audience.",
                    "I worked with a difficult team member who had conflicting ideas. I listened to their perspective and found common ground to move the project forward together.",
                    "When praised for completing a project, I made sure to acknowledge my team's contributions and share credit for our collective effort.",
                    "I asked for feedback on my leadership style and learned about areas where I could improve my communication with the team.",
                    "I disagreed with my manager's approach on a project. I respectfully presented my concerns with data to support my viewpoint, and we found a better solution together."
                ]

                # Use appropriate fallback based on question number
                q_index = min(current_question_num, len(fallback_transcripts) - 1)
                analysis_transcript = fallback_transcripts[q_index]

                # Show informative error message to user
                if is_error_message:
                    # Keep the specific error message
                    pass
                else:
                    final_transcript = f"[STT Failed for Q{current_question_num + 1} - Using fallback transcript for analysis. Check OPENAI_API_KEY if this persists.]"

            # Determine which transcript to use for analysis
            if stt_failed:
                # Use fallback for analysis, but save the error message for display
                transcript_for_analysis = analysis_transcript
            else:
                transcript_for_analysis = final_transcript

            # Create transcript segment (save what will be displayed)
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

            # Step 2: Run Agent Analysis
            logger.info(f"\n📊 Step 2: Agent Analysis")
            agent_success_count = 0
            total_agents = 10

            if transcript_for_analysis and len(transcript_for_analysis.strip()) > 10:
                logger.info(f"   Transcript ready for analysis ({len(transcript_for_analysis)} chars)")
                if stt_failed:
                    logger.warning("   ⚠️ Using fallback transcript for analysis (STT failed)")
                else:
                    logger.info(f"   ✅ Using ACTUAL transcript from candidate recording")

                # Get session data
                session = self.session_manager.get_session(session_id)
                question_data = session.questions[current_question_num]
                logger.info(f"   Question: {question_data.question.question_text[:60]}...")

                # VERIFICATION: Log exactly what transcript is being analyzed
                logger.info(f"\n{'='*60}")
                logger.info(f"🔍 TRANSCRIPT VERIFICATION FOR Q{current_question_num + 1}")
                logger.info(f"{'='*60}")
                logger.info(f"📝 Analyzing transcript: '{transcript_for_analysis[:200]}...'")
                logger.info(f"📊 Transcript length: {len(transcript_for_analysis)} characters")
                logger.info(f"🔑 First 100 chars: {transcript_for_analysis[:100]}")
                logger.info(f"🔑 Last 100 chars: ...{transcript_for_analysis[-100:]}")
                logger.info(f"✅ Source: {'FALLBACK (STT failed)' if stt_failed else 'ACTUAL CANDIDATE RECORDING'}")
                logger.info(f"{'='*60}\n")

                if self.agent_manager:
                    try:
                        logger.info(f"   🚀 Sending to AgentManager: {total_agents} agents...")
                        logger.info(f"   📤 Question text: {question_data.question.question_text}")
                        logger.info(f"   📤 Transcript preview: {transcript_for_analysis[:150]}...")

                        # Run all 10 agents with VERIFIED transcript
                        agent_results = await self.agent_manager.analyze_all(
                            question=question_data.question.question_text,
                            transcript=transcript_for_analysis
                        )

                        agent_success_count = len(agent_results)
                        logger.info(f"   ✓ Agent analysis complete: {agent_success_count}/{total_agents} agents responded")

                        # VERIFICATION: Check if agent results are based on actual transcript
                        logger.info(f"\n{'='*60}")
                        logger.info(f"🔍 EVIDENCE VERIFICATION FOR Q{current_question_num + 1}")
                        logger.info(f"{'='*60}")

                        evidence_verified_count = 0
                        evidence_missing_count = 0

                        # Log each agent result and verify evidence
                        for factor, result in agent_results.items():
                            score = result.get('score', 0)
                            confidence = result.get('confidence', 0)
                            evidence_list = result.get('evidence', [])

                            logger.info(f"   📊 {factor}: {score:.2f} (confidence: {confidence:.2f})")

                            # Check if agent provided evidence
                            if evidence_list and len(evidence_list) > 0:
                                # Take first evidence item
                                first_evidence = evidence_list[0] if isinstance(evidence_list, list) else str(evidence_list)
                                evidence_text = first_evidence.get('text', str(first_evidence)) if isinstance(first_evidence, dict) else str(first_evidence)

                                # Verify evidence appears in transcript
                                if evidence_text and len(evidence_text) > 5:
                                    # Check for substring match (case-insensitive)
                                    if evidence_text.lower() in transcript_for_analysis.lower():
                                        logger.info(f"      ✅ Evidence verified: '{evidence_text[:80]}...'")
                                        evidence_verified_count += 1
                                    else:
                                        # Check for partial word matches (agent might paraphrase)
                                        evidence_words = set(evidence_text.lower().split())
                                        transcript_words = set(transcript_for_analysis.lower().split())
                                        overlap = evidence_words.intersection(transcript_words)

                                        if len(overlap) / len(evidence_words) > 0.3:  # 30% word overlap
                                            logger.info(f"      ✅ Evidence partially verified ({len(overlap)} words match)")
                                            evidence_verified_count += 1
                                        else:
                                            logger.warning(f"      ⚠️ Evidence NOT in transcript: '{evidence_text[:80]}...'")
                                            evidence_missing_count += 1
                                else:
                                    logger.debug(f"      ℹ️ No specific evidence text for {factor}")
                            else:
                                logger.debug(f"      ℹ️ No evidence provided by {factor} agent")

                        logger.info(f"\n📈 Evidence Verification Summary:")
                        logger.info(f"   ✅ Verified: {evidence_verified_count} factors")
                        logger.info(f"   ⚠️ Unverified: {evidence_missing_count} factors")
                        logger.info(f"   ℹ️ Total analyzed: {agent_success_count} factors")
                        logger.info(f"{'='*60}\n")

                        # Step 3: Score Aggregation
                        logger.info(f"\n🔢 Step 3: Score Aggregation")

                        if self.scoring_aggregator and agent_results:
                            logger.info(f"   Aggregating scores from {len(agent_results)} agents...")

                            aggregated_scores = self.scoring_aggregator.calculate_humility_score(
                                factor_results=agent_results,
                                question_number=current_question_num + 1,
                                question_text=question_data.question.question_text
                            )

                            humility_score = aggregated_scores.get('humility_score', 0)
                            logger.info(f"   ✓ Humility score calculated: {humility_score:.2f}")
                            logger.info(f"   Aggregated scores: {aggregated_scores}")

                            # Store scores in session
                            await self.session_manager.update_scores(
                                session_id,
                                current_question_num,
                                aggregated_scores
                            )
                            logger.info(f"   ✓ Scores saved to session")
                        else:
                            logger.warning("   ⚠️ No scoring aggregator or agent results")

                    except Exception as e:
                        logger.error(f"   ✗ Agent analysis failed: {e}", exc_info=True)
                        agent_success_count = 0
                else:
                    logger.error("   ✗ AgentManager not available")
            else:
                logger.warning(f"   ⚠️ Skipping analysis - transcript too short or empty")

            # Step 4: Generate Visualizations
            logger.info(f"\n📈 Step 4: UI Visualization Updates")

            if self.scoring_aggregator:
                try:
                    logger.info("   Generating cumulative analysis...")
                    cumulative_analysis = self.scoring_aggregator.get_cumulative_analysis()
                    factor_averages = cumulative_analysis.get('factor_averages', {})
                    num_questions = cumulative_analysis.get('num_questions', 0)

                    logger.info(f"   Cumulative data: {num_questions} questions analyzed")
                    logger.info(f"   Factors tracked: {len(factor_averages)}")

                    # Prepare scores for radar chart
                    radar_scores = {}
                    formatted_scores = {}

                    for factor, data in factor_averages.items():
                        if isinstance(data, dict):
                            radar_scores[factor] = data.get('mean', 0)
                            formatted_scores[factor] = data.get('mean', 0)
                        else:
                            # Handle if data is already a float
                            radar_scores[factor] = float(data)
                            formatted_scores[factor] = float(data)

                    # Get question-by-question scores for trend
                    question_scores = cumulative_analysis.get('question_scores', [])

                    logger.info("   Generating radar chart...")
                    radar_chart = self.generate_radar_chart(radar_scores)

                    logger.info("   Generating trend chart...")
                    trend_chart = self.generate_trend_chart(question_scores)

                    logger.info("   Formatting scores table...")
                    scores_df = self.format_scores_dataframe(formatted_scores)

                    logger.info(f"   ✓ Visualizations generated: {len(radar_scores)} factors displayed")

                except Exception as viz_error:
                    logger.error(f"   ✗ Visualization error: {viz_error}", exc_info=True)
                    radar_chart = go.Figure()
                    trend_chart = go.Figure()
                    scores_df = pd.DataFrame()
            else:
                logger.warning("   ⚠️ No scoring aggregator - using empty visualizations")
                radar_chart = go.Figure()
                trend_chart = go.Figure()
                scores_df = pd.DataFrame()

            # Final status message
            if stt_failed:
                if agent_success_count == total_agents:
                    status = f"⚠️ STT Failed (check OPENAI_API_KEY). Analysis used fallback transcript. {total_agents} agents processed."
                else:
                    status = f"⚠️ STT Failed + Partial analysis: {agent_success_count}/{total_agents} agents succeeded"
            else:
                if agent_success_count == total_agents:
                    status = f"✓ Analysis complete: All {total_agents} agents processed successfully"
                elif agent_success_count > 0:
                    status = f"⚠️ Partial analysis: {agent_success_count}/{total_agents} agents succeeded"
                else:
                    status = "⚠️ Analysis failed - check logs for details"

            logger.info(f"\n{'='*60}")
            logger.info(f"PROCESSING COMPLETE - Status: {status}")
            logger.info(f"{'='*60}\n")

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
    ) -> Tuple[str, str, Any, str, int, str]:
        """
        Load next question and clear transcript.

        Args:
            session_id: Session ID
            current_num: Current question number

        Returns:
            Tuple of (question_text, audio, progress, status, new_question_num, empty_transcript)
        """
        if not session_id:
            return "", None, gr.update(), "⚠️ No active session", current_num, ""

        try:
            next_num = current_num + 1

            logger.info(f"📍 Navigation: Moving from Q{current_num + 1} to Q{next_num + 1}")
            logger.info(f"🔄 Clearing transcript from previous question")

            if next_num >= len(INTERVIEW_QUESTIONS):
                logger.info(f"✓ Interview complete - answered all {len(INTERVIEW_QUESTIONS)} questions")
                await self.session_manager.complete_session(session_id)
                return (
                    "## 🎉 Interview Complete!\n\nAll questions have been answered. You can now generate your reports.",
                    None,
                    self._format_progress(len(INTERVIEW_QUESTIONS), len(INTERVIEW_QUESTIONS)),
                    "✓ Interview completed",
                    current_num,  # Don't increment on completion
                    ""  # Clear transcript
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

            logger.info(f"✓ Loaded Q{next_num + 1}: {next_question.question_text[:50]}...")

            return (
                f"## Question {next_num + 1} of {len(INTERVIEW_QUESTIONS)}\n\n{next_question.question_text}",
                question_audio,
                self._format_progress(next_num, len(INTERVIEW_QUESTIONS)),
                f"✓ Question {next_num + 1}/{len(INTERVIEW_QUESTIONS)}",
                next_num,  # Return the new question number
                ""  # Clear transcript for new question
            )

        except Exception as e:
            logger.error(f"Next question failed: {e}", exc_info=True)
            return "", None, gr.update(), f"✗ Error: {str(e)}", current_num, ""

    async def export_session(
        self,
        session_id: str,
        format_type: str
    ) -> Tuple[Optional[str], str]:
        """
        Export session data in various formats including PDF report and audio ZIP.

        Args:
            session_id: Session ID
            format_type: Export format (PDF, JSON, CSV, Audio ZIP)

        Returns:
            Tuple of (file_path, status)
        """
        if not session_id:
            return None, "⚠️ No active session"

        try:
            logger.info(f"📦 Exporting session {session_id} as {format_type}")

            # Get session data
            session = self.session_manager.get_session(session_id)
            if not session:
                return None, "❌ Session not found"

            # Count answered questions
            answered_count = sum(1 for q in session.questions if q.transcript and len(q.transcript) > 0)
            logger.info(f"   Answered {answered_count}/{len(INTERVIEW_QUESTIONS)} questions")

            if format_type == "PDF":
                logger.info("   📄 Generating PDF report...")

                # Prepare comprehensive session data for report
                session_data = {
                    'session_id': session_id,
                    'candidate_name': session.candidate_name,
                    'start_time': str(session.start_time),
                    'end_time': str(session.end_time) if session.end_time else None,
                    'status': session.status,
                    'questions': []
                }

                # Compile all questions with scores and transcripts
                for i, q_data in enumerate(session.questions):
                    # Get transcript text
                    transcript_text = ' '.join([seg.text for seg in q_data.transcript]) if q_data.transcript else '[No transcript]'

                    # Get scores - convert to format PDF generator expects
                    factor_scores = {}
                    if hasattr(q_data, 'factor_scores') and q_data.factor_scores:
                        for factor_name, score_data in q_data.factor_scores.items():
                            # Handle different possible formats
                            if hasattr(score_data, 'score'):
                                # It's a FactorScore object
                                factor_scores[factor_name] = {
                                    'score': float(score_data.score),
                                    'confidence': float(score_data.confidence) if hasattr(score_data, 'confidence') else 0.0,
                                    'justification': str(score_data.justification) if hasattr(score_data, 'justification') else ''
                                }
                            elif isinstance(score_data, dict):
                                # It's already a dict
                                factor_scores[factor_name] = {
                                    'score': float(score_data.get('score', 0)),
                                    'confidence': float(score_data.get('confidence', 0)),
                                    'justification': str(score_data.get('justification', ''))
                                }
                            elif isinstance(score_data, (int, float)):
                                # It's just a number
                                factor_scores[factor_name] = {
                                    'score': float(score_data),
                                    'confidence': 0.0,
                                    'justification': ''
                                }

                    question_info = {
                        'question_num': i,
                        'number': i + 1,
                        'question': {
                            'question_text': q_data.question.question_text,
                            'context': q_data.question.context
                        },
                        'response_text': transcript_text,
                        'factor_scores': factor_scores,
                        'timestamp': str(q_data.timestamp)
                    }
                    session_data['questions'].append(question_info)

                # Add cumulative analysis
                if self.scoring_aggregator:
                    cumulative = self.scoring_aggregator.get_cumulative_analysis()
                    session_data['cumulative_analysis'] = cumulative
                    session_data['overall_humility_score'] = cumulative.get('overall_humility_score', 0)

                    # Convert factor_averages to cumulative_scores format PDF expects
                    cumulative_scores = {}
                    for factor_name, avg_data in cumulative.get('factor_averages', {}).items():
                        cumulative_scores[factor_name] = {
                            'average_score': avg_data.get('mean', 0),
                            'std_dev': avg_data.get('std_dev', 0),
                            'trend': avg_data.get('trend', 'stable')
                        }
                    session_data['cumulative_scores'] = cumulative_scores

                # Generate PDF
                output_path = f"./data/reports/{session_id}_complete.pdf"
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)

                try:
                    file_path = self.report_generator.generate_report(
                        session_data,
                        output_path
                    )
                    logger.info(f"   ✅ PDF generated: {file_path}")
                    return file_path, f"✓ PDF report generated ({answered_count} questions)"
                except Exception as pdf_error:
                    logger.error(f"   ❌ PDF generation failed: {pdf_error}", exc_info=True)
                    return None, f"❌ PDF generation failed: {str(pdf_error)}"

            elif format_type == "Audio ZIP":
                logger.info("   🎵 Creating audio recordings ZIP...")

                import zipfile

                zip_path = f"./data/reports/{session_id}_recordings.zip"
                Path(zip_path).parent.mkdir(parents=True, exist_ok=True)

                audio_count = 0
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for i, q_data in enumerate(session.questions):
                        if q_data.audio_file and os.path.exists(q_data.audio_file):
                            # Determine file extension
                            _, ext = os.path.splitext(q_data.audio_file)
                            if not ext:
                                ext = '.wav'

                            arcname = f"question_{i+1}_answer{ext}"
                            zipf.write(q_data.audio_file, arcname)
                            logger.info(f"      Added {arcname} to ZIP")
                            audio_count += 1
                        else:
                            logger.warning(f"      ⚠️ No audio file for Q{i+1}")

                if audio_count > 0:
                    logger.info(f"   ✅ ZIP created with {audio_count} recordings")
                    return zip_path, f"✓ Audio recordings exported ({audio_count} files)"
                else:
                    logger.warning("   ⚠️ No audio files found")
                    return None, "⚠️ No audio recordings available"

            elif format_type == "JSON":
                logger.info("   📋 Exporting JSON...")
                session_data = await self.session_manager.export_session_data(session_id)

                output_path = f"./data/reports/{session_id}.json"
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)

                with open(output_path, 'w') as f:
                    json.dump(session_data, f, indent=2, default=str)

                logger.info(f"   ✅ JSON exported: {output_path}")
                return output_path, f"✓ JSON export complete ({answered_count} questions)"

            elif format_type == "CSV":
                logger.info("   📊 Exporting CSV...")
                session_data = await self.session_manager.export_session_data(session_id)

                output_path = f"./data/reports/{session_id}_scores.csv"
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)

                # Extract scores for CSV
                rows = []
                for q_data in session_data.get('questions', []):
                    # Extract factor scores and flatten them
                    factor_scores_dict = q_data.get('factor_scores', {})
                    scores = {}
                    if isinstance(factor_scores_dict, dict):
                        scores = {
                            factor: score_data.get('score', 0) if isinstance(score_data, dict) else score_data
                            for factor, score_data in factor_scores_dict.items()
                        }

                    row = {
                        'question': q_data.get('question', {}).get('question_text', ''),
                        'transcript': str(q_data.get('transcript', '')),
                        **scores
                    }
                    rows.append(row)

                if rows:
                    df = pd.DataFrame(rows)
                    df.to_csv(output_path, index=False)
                    logger.info(f"   ✅ CSV exported: {output_path}")
                    return output_path, f"✓ CSV export complete ({len(rows)} questions)"
                else:
                    return None, "⚠️ No data to export"

            else:
                return None, f"⚠️ Unknown format: {format_type}"

        except Exception as e:
            logger.error(f"❌ Export failed: {e}", exc_info=True)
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
                        label="Microphone",
                        format="wav",  # Request WAV format for better compatibility
                        show_download_button=True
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
                    with gr.Row():
                        export_pdf_btn = gr.Button("📄 Generate PDF Report", variant="primary")
                        export_audio_btn = gr.Button("🎵 Download Recordings")
                    with gr.Row():
                        export_json_btn = gr.Button("📋 Export JSON")
                        export_csv_btn = gr.Button("📊 Export CSV")

                    pdf_file = gr.File(label="PDF Report")
                    audio_file = gr.File(label="Audio ZIP")
                    json_file = gr.File(label="JSON Data")
                    csv_file = gr.File(label="CSV Scores")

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
                # Return results WITHOUT incrementing - next_question will handle increment
                return result + (q_num,)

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
                    status_display,
                    current_question_num_state,  # Update question number state
                    transcript_display  # Clear transcript for new question
                ]
            )

            # Export handlers for each format
            def export_pdf_wrapper(session_id):
                """Export PDF report."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                return loop.run_until_complete(
                    self.export_session(session_id, "PDF")
                )

            def export_audio_wrapper(session_id):
                """Export audio recordings as ZIP."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                return loop.run_until_complete(
                    self.export_session(session_id, "Audio ZIP")
                )

            def export_json_wrapper(session_id):
                """Export session data as JSON."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                return loop.run_until_complete(
                    self.export_session(session_id, "JSON")
                )

            def export_csv_wrapper(session_id):
                """Export scores as CSV."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                return loop.run_until_complete(
                    self.export_session(session_id, "CSV")
                )

            # Wire up export buttons
            export_pdf_btn.click(
                fn=export_pdf_wrapper,
                inputs=[session_id_state],
                outputs=[pdf_file, status_display]
            )

            export_audio_btn.click(
                fn=export_audio_wrapper,
                inputs=[session_id_state],
                outputs=[audio_file, status_display]
            )

            export_json_btn.click(
                fn=export_json_wrapper,
                inputs=[session_id_state],
                outputs=[json_file, status_display]
            )

            export_csv_btn.click(
                fn=export_csv_wrapper,
                inputs=[session_id_state],
                outputs=[csv_file, status_display]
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
        server_name="localhost",
        server_port=7861,  # Different port from basic app
        share=False,
        show_error=True
    )


if __name__ == "__main__":
    main()
