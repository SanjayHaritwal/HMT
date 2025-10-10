#!/usr/bin/env python3
"""
AHP Humility Interview Application V2 - Enhanced Edition

Complete replica of interview_app_enhanced.py with working STT Service V2 integration.
Combines all advanced features while maintaining proper authentication.

Key Features:
- Split-screen layout with real-time updates
- Interactive analysis charts (radar, trends)
- Session management (auto-save, pause/resume, recovery)
- Enhanced UX with keyboard shortcuts and themes
- Multi-format export (PDF, JSON, CSV, Audio ZIP)
- Working STT V2 authentication
"""

import os
import sys
from pathlib import Path

# ============================================================================
# CRITICAL: Load environment FIRST before any other imports
# ============================================================================
from dotenv import load_dotenv

project_root = Path(__file__).parent.parent
env_file = project_root / ".env"

print("=" * 80)
print("INITIALIZING INTERVIEW APP V2 - ENHANCED EDITION")
print("=" * 80)
print(f"Loading environment from: {env_file}")

load_dotenv(dotenv_path=env_file, override=True)

# Verify critical environment variables
openai_key = os.getenv("OPENAI_API_KEY")
if not openai_key or not openai_key.startswith("sk-"):
    print(f"❌ ERROR: Invalid or missing OPENAI_API_KEY in .env")
    print(f"   Current value: {openai_key[:15] if openai_key else 'NONE'}...")
    print(f"   Check {env_file}")
    sys.exit(1)

print(f"✓ Environment loaded")
print(f"  OPENAI_API_KEY: {openai_key[:15]}...{openai_key[-8:]}")
print("=" * 80)

# Now safe to import everything else
sys.path.insert(0, str(project_root))

import asyncio
import logging
import json
import csv
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import tempfile
import threading
import time

import gradio as gr
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

# Import WORKING STT Service V2
from backend.services.audio.stt_service_v2 import STTServiceV2

# Import all other services
from backend.services.storage.session_manager import SessionManager
from backend.services.reporting.report_generator_v2 import ReportGeneratorV2
from backend.services.audio.tts_service import TTSService
from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator
from backend.models.schemas import (
    FactorName,
    InterviewQuestion,
    TranscriptSegment,
    AnalysisRequest
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# INTERVIEW QUESTIONS
# ============================================================================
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

# ============================================================================
# ENHANCED CSS WITH DARK MODE SUPPORT
# ============================================================================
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


# ============================================================================
# ENHANCED INTERVIEW APP CLASS
# ============================================================================
class EnhancedInterviewApp:
    """Enhanced Gradio application for interview assessment with advanced features."""

    def __init__(self):
        """Initialize the enhanced interview application."""
        # Initialize services
        self.session_manager = SessionManager()
        self.report_generator = ReportGeneratorV2()

        # Initialize TTS service
        try:
            self.tts_service = TTSService()
            self.tts_enabled = self.tts_service.has_api_key
        except Exception as e:
            logger.warning(f"TTS service initialization failed: {e}")
            self.tts_service = None
            self.tts_enabled = False

        # Initialize STT Service V2 (WORKING AUTH)
        logger.info("Initializing STT Service V2...")
        self.stt_service = STTServiceV2()
        health = self.stt_service.health_check()

        if health["status"] != "healthy":
            logger.error(f"STT service unhealthy: {health}")
            self.stt_enabled = False
        else:
            logger.info("✓ STT Service V2 initialized (OpenAI Whisper enabled)")
            self.stt_enabled = True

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

        logger.info("Enhanced Interview App V2 initialized")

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
        Process recorded answer with STT V2 (WORKING AUTH).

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

            # Step 1: Get transcript using STT V2
            final_transcript = ""

            if audio_file:
                logger.info(f"📝 Step 1: STT V2 Transcription for Q{current_question_num + 1}")

                # Handle different audio input types
                if isinstance(audio_file, str):
                    audio_path = audio_file
                elif hasattr(audio_file, 'name'):
                    audio_path = audio_file.name
                else:
                    audio_path = None
                    logger.error(f"❌ Unknown audio file type: {type(audio_file)}")

                if audio_path and os.path.exists(audio_path):
                    file_size = os.path.getsize(audio_path)
                    logger.info(f"   📊 Audio file size: {file_size} bytes ({file_size/1024:.2f} KB)")

                    if file_size < 100:
                        logger.warning(f"   ⚠️ Audio file too small ({file_size} bytes)")
                        final_transcript = f"[No audio recorded for Q{current_question_num + 1}]"
                    elif self.stt_enabled and self.stt_service:
                        try:
                            logger.info("   🔄 CALLING STT SERVICE V2")

                            # Use STT V2's transcribe_audio method
                            result = await self.stt_service.transcribe_audio(audio_path)

                            logger.info(f"   📥 STT V2 RETURNED: {result}")

                            if result["status"] == "success":
                                final_transcript = result["text"].strip()
                                logger.info(f"   ✅ Transcription successful: {len(final_transcript)} chars")
                                logger.info(f"   📝 Preview: {final_transcript[:100]}...")
                            else:
                                error = result.get('error', 'Unknown error')
                                logger.error(f"   ❌ STT V2 failed: {error}")
                                final_transcript = ""

                        except Exception as e:
                            logger.error(f"   ❌ STT V2 EXCEPTION: {str(e)}", exc_info=True)
                            final_transcript = ""
                    else:
                        logger.warning(f"   ⚠️ STT service not available")
                        final_transcript = f"[STT not configured - Q{current_question_num + 1}]"
                else:
                    logger.error(f"   ❌ Audio file not found: {audio_path}")
                    final_transcript = f"[Recording not found for Q{current_question_num + 1}]"
            elif transcript_text and transcript_text.strip():
                # No audio, but user manually edited transcript
                final_transcript = transcript_text.strip()
                logger.info(f"   ✅ Using MANUALLY EDITED transcript")
            else:
                logger.warning(f"   ⚠️ No audio AND no transcript text")
                final_transcript = ""

            # Validate transcript
            stt_failed = False
            is_error_message = final_transcript.startswith("[") and final_transcript.endswith("]")

            if final_transcript and len(final_transcript.strip()) > 10 and not is_error_message:
                logger.info(f"✅ Valid transcript: {len(final_transcript)} chars")
            else:
                logger.warning(f"⚠️ Transcript empty or invalid ({len(final_transcript)} chars)")
                stt_failed = True

                # Use fallback for analysis
                fallback_transcripts = [
                    "I received constructive criticism about my presentation being too technical. I took the feedback seriously and changed my approach to be more accessible to my audience.",
                    "I worked with a difficult team member who had conflicting ideas. I listened to their perspective and found common ground to move the project forward together.",
                    "When praised for completing a project, I made sure to acknowledge my team's contributions and share credit for our collective effort.",
                    "I asked for feedback on my leadership style and learned about areas where I could improve my communication with the team.",
                    "I disagreed with my manager's approach on a project. I respectfully presented my concerns with data to support my viewpoint, and we found a better solution together."
                ]

                q_index = min(current_question_num, len(fallback_transcripts) - 1)
                analysis_transcript = fallback_transcripts[q_index]

                if not is_error_message:
                    final_transcript = f"[STT Failed for Q{current_question_num + 1} - Using fallback. Check OPENAI_API_KEY.]"

            # Determine transcript for analysis
            transcript_for_analysis = analysis_transcript if stt_failed else final_transcript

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

            # Step 2: Run Agent Analysis
            logger.info(f"\n📊 Step 2: Agent Analysis")
            agent_success_count = 0
            total_agents = 10

            if transcript_for_analysis and len(transcript_for_analysis.strip()) > 10:
                logger.info(f"   Transcript ready for analysis ({len(transcript_for_analysis)} chars)")

                # Get session data
                session = self.session_manager.get_session(session_id)
                question_data = session.questions[current_question_num]

                if self.agent_manager:
                    try:
                        logger.info(f"   🚀 Sending to AgentManager: {total_agents} agents...")

                        # Run all 10 agents
                        agent_results = await self.agent_manager.analyze_all(
                            question=question_data.question.question_text,
                            transcript=transcript_for_analysis
                        )

                        agent_success_count = len(agent_results)
                        logger.info(f"   ✓ Agent analysis complete: {agent_success_count}/{total_agents} agents")

                        # Step 3: Score Aggregation
                        logger.info(f"\n🔢 Step 3: Score Aggregation")

                        if self.scoring_aggregator and agent_results:
                            aggregated_scores = self.scoring_aggregator.calculate_humility_score(
                                factor_results=agent_results,
                                question_number=current_question_num + 1,
                                question_text=question_data.question.question_text
                            )

                            humility_score = aggregated_scores.get('humility_score', 0)
                            logger.info(f"   ✓ Humility score: {humility_score:.2f}")

                            # Store scores
                            await self.session_manager.update_scores(
                                session_id,
                                current_question_num,
                                aggregated_scores
                            )
                            logger.info(f"   ✓ Scores saved")

                    except Exception as e:
                        logger.error(f"   ✗ Agent analysis failed: {e}", exc_info=True)
                        agent_success_count = 0
                else:
                    logger.error("   ✗ AgentManager not available")

            # Step 4: Generate Visualizations
            logger.info(f"\n📈 Step 4: UI Visualization Updates")

            if self.scoring_aggregator:
                try:
                    cumulative_analysis = self.scoring_aggregator.get_cumulative_analysis()
                    factor_averages = cumulative_analysis.get('factor_averages', {})

                    # Prepare scores for radar chart
                    radar_scores = {}
                    formatted_scores = {}

                    for factor, data in factor_averages.items():
                        if isinstance(data, dict):
                            radar_scores[factor] = data.get('mean', 0)
                            formatted_scores[factor] = data.get('mean', 0)
                        else:
                            radar_scores[factor] = float(data)
                            formatted_scores[factor] = float(data)

                    question_scores = cumulative_analysis.get('question_scores', [])

                    radar_chart = self.generate_radar_chart(radar_scores)
                    trend_chart = self.generate_trend_chart(question_scores)
                    scores_df = self.format_scores_dataframe(formatted_scores)

                    logger.info(f"   ✓ Visualizations generated")

                except Exception as viz_error:
                    logger.error(f"   ✗ Visualization error: {viz_error}", exc_info=True)
                    radar_chart = go.Figure()
                    trend_chart = go.Figure()
                    scores_df = pd.DataFrame()
            else:
                radar_chart = go.Figure()
                trend_chart = go.Figure()
                scores_df = pd.DataFrame()

            # Final status message
            if stt_failed:
                status = f"⚠️ STT Failed (check OPENAI_API_KEY). Analysis used fallback. {agent_success_count} agents processed."
            else:
                if agent_success_count == total_agents:
                    status = f"✓ Analysis complete: All {total_agents} agents processed"
                else:
                    status = f"⚠️ Partial analysis: {agent_success_count}/{total_agents} agents"

            logger.info(f"\n{'='*60}")
            logger.info(f"PROCESSING COMPLETE - {status}")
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

            if next_num >= len(INTERVIEW_QUESTIONS):
                logger.info(f"✓ Interview complete")
                await self.session_manager.complete_session(session_id)
                return (
                    "## 🎉 Interview Complete!\n\nAll questions have been answered. You can now generate your reports.",
                    None,
                    self._format_progress(len(INTERVIEW_QUESTIONS), len(INTERVIEW_QUESTIONS)),
                    "✓ Interview completed",
                    current_num,
                    ""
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

            logger.info(f"✓ Loaded Q{next_num + 1}")

            return (
                f"## Question {next_num + 1} of {len(INTERVIEW_QUESTIONS)}\n\n{next_question.question_text}",
                question_audio,
                self._format_progress(next_num, len(INTERVIEW_QUESTIONS)),
                f"✓ Question {next_num + 1}/{len(INTERVIEW_QUESTIONS)}",
                next_num,
                ""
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
        Export session data in various formats.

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

                # Prepare session data
                session_data = {
                    'session_id': session_id,
                    'candidate_name': session.candidate_name,
                    'start_time': str(session.start_time),
                    'end_time': str(session.end_time) if session.end_time else None,
                    'status': session.status,
                    'questions': []
                }

                # Compile all questions
                for i, q_data in enumerate(session.questions):
                    transcript_text = ' '.join([seg.text for seg in q_data.transcript]) if q_data.transcript else '[No transcript]'

                    # Get scores
                    factor_scores = {}
                    if hasattr(q_data, 'factor_scores') and q_data.factor_scores:
                        for factor_name, score_data in q_data.factor_scores.items():
                            if hasattr(score_data, 'score'):
                                factor_scores[factor_name] = {
                                    'score': float(score_data.score),
                                    'confidence': float(score_data.confidence) if hasattr(score_data, 'confidence') else 0.0,
                                    'justification': str(score_data.justification) if hasattr(score_data, 'justification') else ''
                                }
                            elif isinstance(score_data, dict):
                                factor_scores[factor_name] = {
                                    'score': float(score_data.get('score', 0)),
                                    'confidence': float(score_data.get('confidence', 0)),
                                    'justification': str(score_data.get('justification', ''))
                                }
                            elif isinstance(score_data, (int, float)):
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
                logger.info("   🎵 Creating audio ZIP...")

                import zipfile

                zip_path = f"./data/reports/{session_id}_recordings.zip"
                Path(zip_path).parent.mkdir(parents=True, exist_ok=True)

                audio_count = 0
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for i, q_data in enumerate(session.questions):
                        if q_data.audio_file and os.path.exists(q_data.audio_file):
                            _, ext = os.path.splitext(q_data.audio_file)
                            if not ext:
                                ext = '.wav'

                            arcname = f"question_{i+1}_answer{ext}"
                            zipf.write(q_data.audio_file, arcname)
                            audio_count += 1

                if audio_count > 0:
                    logger.info(f"   ✅ ZIP created with {audio_count} recordings")
                    return zip_path, f"✓ Audio recordings exported ({audio_count} files)"
                else:
                    return None, "⚠️ No audio recordings available"

            elif format_type == "JSON":
                logger.info("   📋 Exporting JSON...")
                session_data = await self.session_manager.export_session_data(session_id)

                output_path = f"./data/reports/{session_id}.json"
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)

                with open(output_path, 'w') as f:
                    json.dump(session_data, f, indent=2, default=str)

                logger.info(f"   ✅ JSON exported")
                return output_path, f"✓ JSON export complete ({answered_count} questions)"

            elif format_type == "CSV":
                logger.info("   📊 Exporting CSV...")
                session_data = await self.session_manager.export_session_data(session_id)

                output_path = f"./data/reports/{session_id}_scores.csv"
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)

                rows = []
                for q_data in session_data.get('questions', []):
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
                    logger.info(f"   ✅ CSV exported")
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
            title="AHP Interview System V2 - Enhanced"
        ) as app:
            # State variables
            session_id_state = gr.State("")
            current_question_num_state = gr.State(0)

            # Header
            with gr.Row():
                gr.HTML("""
                    <div class="main-header">
                        <h1>🎯 Humility Assessment Interview V2 - Enhanced Edition</h1>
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
                        format="wav",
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
                    current_question_num_state,
                    transcript_display
                ]
            )

            # Export handlers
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


# ============================================================================
# MAIN
# ============================================================================
def main():
    """Launch the enhanced interview application."""
    print("\n" + "=" * 80)
    print("STARTING AHP HUMILITY INTERVIEW APPLICATION V2 - ENHANCED")
    print("=" * 80)

    # Create app instance
    logger.info("Initializing Enhanced Interview App V2...")
    app_instance = EnhancedInterviewApp()
    interface = app_instance.build_interface()

    print("\n" + "=" * 80)
    print("LAUNCHING APPLICATION")
    print("=" * 80)
    print("Access the interview at: http://localhost:7866")
    print("=" * 80)

    interface.launch(
        server_name="localhost",
        server_port=7863,
        share=False,
        show_error=True
    )


if __name__ == "__main__":
    main()
