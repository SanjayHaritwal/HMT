#!/usr/bin/env python3
"""
Minimal Gradio Interface Test for AHP Humility Assessment.

This is a simplified version of the main Gradio app for testing the complete flow:
- One question only
- Direct backend calls (no complex state management)
- Detailed console logging at each step
- Tests one complete interview cycle

Use this to debug issues before testing the full application.
"""

import sys
import asyncio
import gradio as gr
from pathlib import Path
import logging

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.services.storage.session_manager import SessionManager
from backend.services.audio.tts_service import TTSService
from backend.services.audio.stt_service import STTService
from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator
from backend.models.schemas import TranscriptSegment
from backend.utils.config_loader import load_questions

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global services
session_manager = None
agent_manager = None
scoring_aggregator = None
tts_service = None
stt_service = None
current_session_id = None


async def initialize_services():
    """Initialize all backend services."""
    global session_manager, agent_manager, scoring_aggregator, tts_service, stt_service

    logger.info("Initializing services...")

    try:
        session_manager = SessionManager()
        logger.info("✓ SessionManager initialized")

        agent_manager = AgentManager(enable_caching=False)
        logger.info(f"✓ AgentManager initialized with {len(agent_manager.agents)} agents")

        scoring_aggregator = ScoringAggregator()
        logger.info("✓ ScoringAggregator initialized")

        tts_service = TTSService()
        logger.info(f"✓ TTS Service initialized (API key: {tts_service.has_api_key})")

        stt_service = STTService()
        logger.info("✓ STT Service initialized")

        return "✓ All services initialized successfully"

    except Exception as e:
        logger.error(f"✗ Initialization failed: {e}", exc_info=True)
        return f"✗ Error: {str(e)}"


async def start_test_session(participant_name: str):
    """Create a new test session."""
    global current_session_id

    if not participant_name:
        participant_name = "Test Participant"

    logger.info(f"Creating session for: {participant_name}")

    try:
        # Create session
        current_session_id = await session_manager.create_session(
            candidate_name=participant_name,
            metadata={"email": "test@example.com"}
        )

        logger.info(f"✓ Session created: {current_session_id}")

        # Load questions from config and add first question to session
        questions = load_questions()
        if not questions:
            raise ValueError("No questions loaded from config")

        first_question = questions[0]
        await session_manager.add_question(
            current_session_id,
            first_question,
            question_num=0
        )

        logger.info(f"✓ Added first question: {first_question.question_text[:100]}...")

        return (
            current_session_id,
            first_question.question_text,
            f"✓ Session started: {current_session_id}"
        )

    except Exception as e:
        logger.error(f"✗ Session creation failed: {e}", exc_info=True)
        return None, "", f"✗ Error: {str(e)}"


async def process_test_answer(session_id: str, mock_answer: str):
    """Process a mock answer through the complete pipeline."""
    if not session_id:
        return "", "", "✗ No active session"

    if not mock_answer.strip():
        mock_answer = "I made a mistake last year and took full responsibility for it. I learned from the experience and implemented better processes."

    logger.info(f"Processing answer for session: {session_id}")
    logger.info(f"Answer length: {len(mock_answer)} chars")

    try:
        # Get session and question
        session = session_manager.get_session(session_id)
        first_question = session.questions[0].question

        # Create transcript
        transcript = [
            TranscriptSegment(
                speaker="candidate",
                text=mock_answer.strip(),
                segment_id="seg_001"
            )
        ]

        logger.info("✓ Transcript created")

        # Run agent analysis
        logger.info("Running agent analysis...")
        agent_results = await agent_manager.analyze_all(
            question=first_question.question_text,
            transcript=mock_answer.strip()
        )

        logger.info(f"✓ Agent analysis complete: {len(agent_results)}/10 agents")

        # Aggregate scores
        logger.info("Aggregating scores...")
        aggregated_scores = scoring_aggregator.calculate_humility_score(
            factor_results=agent_results,
            question_number=1,
            question_text=first_question.question_text
        )

        humility_score = aggregated_scores.get('humility_score', 0)
        logger.info(f"✓ Humility score: {humility_score:.2f}")

        # Get cumulative analysis
        cumulative = scoring_aggregator.get_cumulative_analysis()

        # Format results
        results_text = f"""
**Analysis Results**

**Overall Humility Score:** {humility_score:.2f}/10
**Confidence:** {aggregated_scores.get('confidence', 0):.2f}
**Factors Analyzed:** {len(agent_results)}/10

**Factor Scores:**
"""

        factor_scores = aggregated_scores.get('factor_scores', {})
        sorted_factors = sorted(
            factor_scores.items(),
            key=lambda x: x[1].get('score', 0),
            reverse=True
        )

        for factor_name, factor_data in sorted_factors:
            score = factor_data.get('score', 0)
            results_text += f"\n- **{factor_name}**: {score:.2f}"

        return (
            mock_answer,
            results_text,
            f"✓ Analysis complete ({len(agent_results)}/10 agents)"
        )

    except Exception as e:
        logger.error(f"✗ Processing failed: {e}", exc_info=True)
        return mock_answer, "", f"✗ Error: {str(e)}"


def build_minimal_interface():
    """Build minimal Gradio interface for testing."""
    with gr.Blocks(title="Minimal Test Interface") as app:
        gr.Markdown("# AHP Humility Assessment - Minimal Test Interface")
        gr.Markdown("This is a simplified interface for testing the complete pipeline.")

        with gr.Row():
            with gr.Column():
                gr.Markdown("### 1. Initialize Services")
                init_btn = gr.Button("Initialize Backend", variant="primary")
                init_status = gr.Textbox(label="Initialization Status", interactive=False)

                gr.Markdown("### 2. Start Session")
                participant_name = gr.Textbox(
                    label="Participant Name",
                    value="Test Participant",
                    placeholder="Enter participant name"
                )
                start_btn = gr.Button("Start Session", variant="primary")
                session_id_display = gr.Textbox(label="Session ID", interactive=False)
                question_display = gr.Textbox(
                    label="Question",
                    lines=3,
                    interactive=False
                )
                start_status = gr.Textbox(label="Status", interactive=False)

                gr.Markdown("### 3. Submit Answer")
                mock_answer = gr.Textbox(
                    label="Mock Answer (or leave default)",
                    lines=8,
                    value="""I made a significant mistake last year when I deployed code without proper testing. I was under pressure to meet a deadline and skipped the staging environment. The deployment caused a 2-hour outage affecting thousands of users.

I immediately took full responsibility. I didn't blame the deadline or anyone else. I coordinated the rollback and led the postmortem.

From this experience, I learned to never skip quality gates. The team really helped me recover, and together we implemented better deployment safeguards.

Looking back, while painful, I'm grateful for what I learned. It made me more careful and thoughtful. I now always ask "What could go wrong?" before any deployment."""
                )
                process_btn = gr.Button("Process Answer", variant="primary")

            with gr.Column():
                gr.Markdown("### Results")
                transcript_display = gr.Textbox(
                    label="Transcript",
                    lines=8,
                    interactive=False
                )
                results_display = gr.Markdown(label="Analysis Results")
                process_status = gr.Textbox(label="Status", interactive=False)

        # Hidden state
        session_id_state = gr.State("")

        # Event handlers
        def init_wrapper():
            """Wrapper for async init."""
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(initialize_services())

        def start_wrapper(name):
            """Wrapper for async start."""
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(start_test_session(name))

        def process_wrapper(session_id, answer):
            """Wrapper for async process."""
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(process_test_answer(session_id, answer))

        init_btn.click(
            fn=init_wrapper,
            inputs=[],
            outputs=[init_status]
        )

        start_btn.click(
            fn=start_wrapper,
            inputs=[participant_name],
            outputs=[session_id_state, question_display, start_status]
        )

        # Show session ID when session starts
        session_id_state.change(
            fn=lambda x: x,
            inputs=[session_id_state],
            outputs=[session_id_display]
        )

        process_btn.click(
            fn=process_wrapper,
            inputs=[session_id_state, mock_answer],
            outputs=[transcript_display, results_display, process_status]
        )

    return app


def main():
    """Launch the minimal test interface."""
    print("\n" + "="*80)
    print("AHP HUMILITY ASSESSMENT - MINIMAL GRADIO TEST")
    print("="*80)
    print("\nLaunching test interface...")
    print("Check console for detailed logging")
    print()

    app = build_minimal_interface()

    app.launch(
        server_name="0.0.0.0",
        server_port=7861,  # Different port from main app
        share=False,
        show_error=True
    )


if __name__ == "__main__":
    main()
