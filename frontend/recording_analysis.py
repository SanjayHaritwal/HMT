#!/usr/bin/env python3
"""
AHP Humility Interview - Batch Recording Analysis

Batch processing interface for pre-recorded candidate interview answers.
Reuses all backend components from interview_app_v2.py without code duplication.

Key Features:
- Upload 5 pre-recorded audio files (one per question)
- Identical analysis pipeline as live interview
- Same STT, Agent Analysis, Scoring, and Report Generation
- Professional PDF reports saved to reports/ folder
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
print("INITIALIZING BATCH RECORDING ANALYSIS")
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
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

import gradio as gr

# ============================================================================
# IMPORT REUSABLE COMPONENTS FROM EXISTING CODEBASE
# ============================================================================

# Import questions directly from interview_app_v2.py
from frontend.interview_app_v2 import INTERVIEW_QUESTIONS

# Import all backend services (same as interview_app_v2.py)
from backend.services.audio.stt_service_v2 import STTServiceV2
from backend.services.reporting.report_generator_v2 import ReportGeneratorV2
from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator
from backend.models.schemas import TranscriptSegment

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# BATCH PROCESSING APPLICATION CLASS
# ============================================================================
class BatchRecordingAnalysis:
    """Batch processing application for pre-recorded interview answers."""

    def __init__(self):
        """Initialize the batch analysis application."""
        logger.info("Initializing Batch Recording Analysis...")

        # Initialize STT Service V2 (same as interview_app_v2.py)
        logger.info("Initializing STT Service V2...")
        self.stt_service = STTServiceV2()
        health = self.stt_service.health_check()

        if health["status"] != "healthy":
            logger.error(f"STT service unhealthy: {health}")
            self.stt_enabled = False
        else:
            logger.info("✓ STT Service V2 initialized (OpenAI Whisper enabled)")
            self.stt_enabled = True

        # Initialize AgentManager (same as interview_app_v2.py)
        try:
            self.agent_manager = AgentManager(enable_caching=True)
            logger.info(f"✓ AgentManager initialized with {len(self.agent_manager.agents)} agents")
        except Exception as e:
            logger.error(f"✗ AgentManager initialization failed: {e}")
            self.agent_manager = None

        # Initialize ScoringAggregator (same as interview_app_v2.py)
        try:
            self.scoring_aggregator = ScoringAggregator()
            logger.info("✓ ScoringAggregator initialized")
        except Exception as e:
            logger.error(f"✗ ScoringAggregator initialization failed: {e}")
            self.scoring_aggregator = None

        # Initialize ReportGeneratorV2 (same as interview_app_v2.py)
        try:
            self.report_generator = ReportGeneratorV2()
            logger.info("✓ ReportGeneratorV2 initialized")
        except Exception as e:
            logger.error(f"✗ ReportGeneratorV2 initialization failed: {e}")
            self.report_generator = None

        logger.info("Batch Recording Analysis initialized successfully")

    async def process_batch_interview(
        self,
        candidate_name: str,
        audio_q1: str,
        audio_q2: str,
        audio_q3: str,
        audio_q4: str,
        audio_q5: str,
        progress=gr.Progress()
    ) -> Tuple[str, str, Optional[str]]:
        """
        Process 5 audio files through same pipeline as interview_app_v2.py

        Args:
            candidate_name: Name of candidate
            audio_q1-q5: File paths to audio recordings
            progress: Gradio progress tracker

        Returns:
            Tuple of (status_message, overall_score, report_file_path)
        """
        try:
            # Validation
            audio_files = [audio_q1, audio_q2, audio_q3, audio_q4, audio_q5]
            if not all(audio_files):
                return "❌ Error: Please upload all 5 audio files", "N/A", None

            if not candidate_name or candidate_name.strip() == "":
                return "❌ Error: Please enter candidate name", "N/A", None

            logger.info(f"\n{'='*80}")
            logger.info(f"BATCH PROCESSING: {candidate_name}")
            logger.info(f"{'='*80}")

            progress(0.05, desc="Starting analysis...")

            # Step 1: Transcribe all audio files
            logger.info("\n📝 STEP 1: TRANSCRIPTION (5 audio files)")
            transcripts = []

            for i, audio_path in enumerate(audio_files, 1):
                progress(0.05 + (i * 0.10), desc=f"Transcribing answer {i}/5...")
                logger.info(f"   Transcribing Q{i}: {audio_path}")

                if not os.path.exists(audio_path):
                    return f"❌ Error: Audio file {i} not found", "N/A", None

                file_size = os.path.getsize(audio_path)
                logger.info(f"   File size: {file_size} bytes ({file_size/1024:.2f} KB)")

                if file_size < 100:
                    return f"❌ Error: Audio file {i} too small ({file_size} bytes). Please check recording.", "N/A", None

                # Use same STT service as interview_app_v2.py
                if self.stt_enabled and self.stt_service:
                    result = await self.stt_service.transcribe_audio(audio_path)

                    if result["status"] == "success":
                        transcript = result["text"].strip()
                        logger.info(f"   ✅ Q{i} transcribed: {len(transcript)} chars")
                    else:
                        error = result.get('error', 'Unknown error')
                        logger.error(f"   ❌ STT failed for Q{i}: {error}")
                        return f"❌ Error: Transcription failed for question {i}. Check OPENAI_API_KEY.", "N/A", None
                else:
                    return "❌ Error: STT service not available. Check OPENAI_API_KEY.", "N/A", None

                # Validate transcript length
                if not transcript or len(transcript.strip()) < 10:
                    return f"❌ Error: Transcript too short for question {i}. Please check recording quality.", "N/A", None

                transcripts.append(transcript)

            progress(0.60, desc="Running humility analysis...")

            # Step 2: Analyze each Q&A pair (same as interview_app_v2.py)
            logger.info("\n📊 STEP 2: AGENT ANALYSIS (10 agents x 5 questions)")
            all_question_data = []

            for i, (question, transcript) in enumerate(zip(INTERVIEW_QUESTIONS, transcripts), 1):
                progress(0.60 + (i * 0.05), desc=f"Analyzing answer {i}/5...")
                logger.info(f"   Analyzing Q{i}...")

                # Run agent analysis (same as interview_app_v2.py line 797)
                if self.agent_manager:
                    try:
                        agent_results = await self.agent_manager.analyze_all(
                            question=question.question_text,
                            transcript=transcript
                        )

                        logger.info(f"   ✅ Q{i}: {len(agent_results)} agents completed")

                        # Calculate scores (same as interview_app_v2.py line 809)
                        if self.scoring_aggregator and agent_results:
                            aggregated_scores = self.scoring_aggregator.calculate_humility_score(
                                factor_results=agent_results,
                                question_number=i,
                                question_text=question.question_text
                            )

                            humility_score = aggregated_scores.get('humility_score', 0)
                            logger.info(f"   ✅ Q{i} humility score: {humility_score:.2f}")

                            # Store question data for report
                            factor_scores = {}
                            for factor_name, factor_data in aggregated_scores.get('factor_scores', {}).items():
                                if isinstance(factor_data, dict):
                                    factor_scores[factor_name] = {
                                        'score': factor_data.get('score', 0),
                                        'confidence': factor_data.get('confidence', 0),
                                        'justification': factor_data.get('justification', '')
                                    }
                                else:
                                    factor_scores[factor_name] = {
                                        'score': float(factor_data),
                                        'confidence': 0.8,
                                        'justification': ''
                                    }

                            all_question_data.append({
                                'question_num': i - 1,
                                'number': i,
                                'question': {
                                    'question_text': question.question_text,
                                    'context': question.context
                                },
                                'response_text': transcript,
                                'factor_scores': factor_scores,
                                'timestamp': datetime.now().isoformat()
                            })

                        else:
                            logger.error(f"   ❌ Q{i}: Scoring failed")
                            return f"❌ Error: Analysis failed for question {i}", "N/A", None

                    except Exception as e:
                        logger.error(f"   ❌ Q{i} analysis failed: {e}", exc_info=True)
                        return f"❌ Error: Analysis failed for question {i}: {str(e)}", "N/A", None
                else:
                    return "❌ Error: Agent manager not available", "N/A", None

            progress(0.90, desc="Calculating overall score...")

            # Step 3: Calculate overall score (same as interview_app_v2.py)
            logger.info("\n🔢 STEP 3: OVERALL SCORE CALCULATION")

            if self.scoring_aggregator:
                cumulative_analysis = self.scoring_aggregator.get_cumulative_analysis()
                overall_score = cumulative_analysis.get('overall_humility_score', 0)
                logger.info(f"   ✅ Overall humility score: {overall_score:.2f}")

                # Get factor averages
                cumulative_scores = {}
                for factor_name, avg_data in cumulative_analysis.get('factor_averages', {}).items():
                    cumulative_scores[factor_name] = {
                        'average_score': avg_data.get('mean', 0),
                        'std_dev': avg_data.get('std_dev', 0),
                        'trend': avg_data.get('trend', 'stable')
                    }
            else:
                return "❌ Error: Score calculation failed", "N/A", None

            progress(0.95, desc="Generating PDF report...")

            # Step 4: Generate PDF report (same as interview_app_v2.py line 1071)
            logger.info("\n📄 STEP 4: PDF REPORT GENERATION")

            # Create reports directory
            reports_dir = project_root / "reports"
            reports_dir.mkdir(exist_ok=True)

            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            candidate_safe_name = candidate_name.strip().replace(" ", "_").replace("/", "_")
            report_filename = f"{candidate_safe_name}_{timestamp}.pdf"
            report_path = reports_dir / report_filename

            # Prepare session data (same format as interview_app_v2.py)
            session_data = {
                'session_id': f"batch_{timestamp}",
                'candidate_name': candidate_name.strip(),
                'start_time': datetime.now().isoformat(),
                'end_time': datetime.now().isoformat(),
                'status': 'completed',
                'questions': all_question_data,
                'cumulative_analysis': cumulative_analysis,
                'cumulative_scores': cumulative_scores,
                'overall_humility_score': overall_score
            }

            # Generate PDF using same report generator
            try:
                generated_path = self.report_generator.generate_report(
                    session_data,
                    str(report_path)
                )
                logger.info(f"   ✅ PDF generated: {generated_path}")
            except Exception as pdf_error:
                logger.error(f"   ❌ PDF generation failed: {pdf_error}", exc_info=True)
                return f"❌ Error: PDF generation failed: {str(pdf_error)}", f"{overall_score:.1f}/10", None

            progress(1.0, desc="Complete!")

            # Generate factor breakdown for display
            factor_breakdown = self._format_factor_breakdown(cumulative_scores)

            # Success message
            status_msg = f"""✅ **Analysis Complete!**

**Candidate:** {candidate_name}
**Overall Humility Score:** {overall_score:.1f}/10

**Factor Breakdown:**
{factor_breakdown}

**Report saved:** `{report_filename}`
**Location:** `reports/{report_filename}`

You can download the PDF report below.
"""

            logger.info(f"\n{'='*80}")
            logger.info(f"BATCH PROCESSING COMPLETE - Overall Score: {overall_score:.1f}/10")
            logger.info(f"{'='*80}\n")

            return status_msg, f"{overall_score:.1f}/10", str(report_path)

        except Exception as e:
            logger.error(f"Batch processing failed: {e}", exc_info=True)
            return f"❌ Error: {str(e)}", "N/A", None

    def _format_factor_breakdown(self, cumulative_scores: Dict[str, Any]) -> str:
        """Format factor scores for display."""
        if not cumulative_scores:
            return "No factor scores available"

        lines = []
        for factor_name, factor_data in cumulative_scores.items():
            if isinstance(factor_data, dict):
                score = factor_data.get('average_score', 0)
            else:
                score = float(factor_data)

            # Format factor name
            display_name = factor_name.replace('_', ' ').title()

            # Determine emoji based on score
            if score >= 7.0:
                emoji = "✅"
            elif score >= 4.0:
                emoji = "⚠️"
            else:
                emoji = "❌"

            lines.append(f"- {emoji} **{display_name}**: {score:.1f}/10")

        return "\n".join(lines)

    def build_interface(self) -> gr.Blocks:
        """Build and return the Gradio interface."""
        with gr.Blocks(
            theme=gr.themes.Soft(primary_hue="indigo", secondary_hue="purple"),
            title="Humility Assessment - Batch Recording Analysis"
        ) as app:

            gr.HTML("""
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                            color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px;
                            box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <h1 style="margin: 0; font-size: 32px;">🎙️ Humility Assessment - Batch Recording Analysis</h1>
                    <p style="font-size: 16px; margin-top: 10px; opacity: 0.9;">
                        Upload 5 pre-recorded interview answers to generate a comprehensive humility assessment report.
                    </p>
                </div>
            """)

            gr.Markdown("""
            ### 📋 Instructions
            1. Enter the candidate's name
            2. Upload one audio file for each question (WAV, MP3, M4A, WEBM)
            3. Click "Analyze Interview" to process all recordings
            4. Download the generated PDF report

            **Note:** This uses the same analysis pipeline as the live interview system, ensuring consistent results.
            """)

            # Candidate Info Section
            with gr.Row():
                candidate_name_input = gr.Textbox(
                    label="👤 Candidate Name",
                    placeholder="John Doe",
                    info="Enter the candidate's full name"
                )

            gr.Markdown("---")
            gr.Markdown("## 📝 Upload Answer Recordings")
            gr.Markdown("Upload one audio file for each interview question below:")

            # 5 Audio Upload Widgets with Questions
            audio_inputs = []

            for i, question in enumerate(INTERVIEW_QUESTIONS, 1):
                with gr.Row():
                    with gr.Column(scale=2):
                        gr.Markdown(f"### Question {i}")
                        gr.Markdown(f"*{question.question_text}*")

                    with gr.Column(scale=1):
                        audio = gr.Audio(
                            label=f"Answer Recording {i}",
                            type="filepath",
                            sources=["upload"],
                            format="wav"
                        )
                        audio_inputs.append(audio)

            gr.Markdown("---")

            # Process Button
            with gr.Row():
                process_btn = gr.Button(
                    "🚀 Analyze Interview",
                    variant="primary",
                    size="lg",
                    scale=2
                )
                clear_btn = gr.Button(
                    "🔄 Clear All",
                    variant="secondary",
                    size="lg",
                    scale=1
                )

            # Results Section
            gr.Markdown("---")
            gr.Markdown("## 📊 Analysis Results")

            with gr.Row():
                with gr.Column(scale=2):
                    status_output = gr.Markdown(
                        "Upload all 5 audio files and click 'Analyze Interview' to begin."
                    )

                with gr.Column(scale=1):
                    score_output = gr.Textbox(
                        label="Overall Humility Score",
                        interactive=False,
                        placeholder="N/A"
                    )

                    report_download = gr.File(
                        label="📄 Download PDF Report",
                        interactive=False
                    )

            # Usage Tips
            gr.Markdown("---")
            gr.Markdown("""
            ### 💡 Tips for Best Results
            - **Audio Quality:** Clear audio improves transcription accuracy
            - **Duration:** Each answer should be 30 seconds to 5 minutes
            - **Order:** Ensure candidates answered the correct question for each file
            - **Format:** Supported formats: WAV, MP3, M4A, WEBM
            - **Reports:** All reports are saved to the `reports/` folder

            ### ❓ Questions Used
            These are the same 5 questions used in the live interview system, ensuring consistency across all assessments.
            """)

            # Event handlers
            def process_wrapper(name, *audio_files):
                """Wrapper to run async function in sync context for Gradio."""
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result = loop.run_until_complete(
                        self.process_batch_interview(name, *audio_files)
                    )
                    return result
                finally:
                    loop.close()

            # Connect button to processing function
            process_btn.click(
                fn=process_wrapper,
                inputs=[candidate_name_input] + audio_inputs,
                outputs=[status_output, score_output, report_download]
            )

            # Clear button handler
            def clear_all():
                return (
                    "",  # candidate name
                    None, None, None, None, None,  # audio inputs
                    "Upload all 5 audio files and click 'Analyze Interview' to begin.",  # status
                    "",  # score
                    None  # report file
                )

            clear_btn.click(
                fn=clear_all,
                inputs=[],
                outputs=[candidate_name_input] + audio_inputs + [status_output, score_output, report_download]
            )

        return app


# ============================================================================
# MAIN
# ============================================================================
def main():
    """Launch the batch recording analysis application."""
    print("\n" + "=" * 80)
    print("STARTING BATCH RECORDING ANALYSIS APPLICATION")
    print("=" * 80)

    # Create app instance
    logger.info("Initializing Batch Recording Analysis...")
    app_instance = BatchRecordingAnalysis()
    interface = app_instance.build_interface()

    print("\n" + "=" * 80)
    print("LAUNCHING APPLICATION")
    print("=" * 80)
    print("Access the batch analysis at: http://localhost:7871")
    print("=" * 80)

    interface.launch(
        server_name="0.0.0.0",
        server_port=7871,
        share=False,
        show_error=True
    )


if __name__ == "__main__":
    main()
