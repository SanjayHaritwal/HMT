#!/usr/bin/env python3
"""
Standalone STT Test Page

Purpose: Isolated Gradio app to test Speech-to-Text functionality end-to-end
without the complexity of the full interview app.

This helps verify:
1. Audio recording works in browser
2. Audio reaches backend correctly
3. STT service can transcribe the audio
4. Results display properly in UI

Usage:
    python tests/stt_test_page.py

Then open http://localhost:7863 in your browser.
"""

import os
import sys
import asyncio
import logging
import traceback
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment
from dotenv import load_dotenv
load_dotenv(project_root / '.env', override=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import Gradio and STT service
import gradio as gr
from backend.services.audio.stt_service import STTService

# Initialize STT service
logger.info("Initializing STT service...")
stt_service = STTService()
logger.info(f"STT service initialized: api_enabled={stt_service.has_api_key}, model={stt_service.model}")


async def transcribe_audio(audio_input):
    """
    Transcribe audio from Gradio audio component.

    Args:
        audio_input: File path (str) from Gradio audio component

    Returns:
        str: Transcript or error message
    """
    logger.info("=" * 80)
    logger.info("TRANSCRIPTION REQUESTED")
    logger.info(f"Audio input type: {type(audio_input)}")
    logger.info(f"Audio input value: {audio_input}")

    try:
        # Check if audio exists
        if audio_input is None:
            logger.error("No audio provided - input is None")
            return "❌ Error: No audio recorded. Please record audio and try again."

        # Gradio audio component returns file path as string
        if isinstance(audio_input, str):
            audio_file = audio_input
            logger.info(f"Audio file path: {audio_file}")

            if not os.path.exists(audio_file):
                logger.error(f"Audio file does not exist: {audio_file}")
                return f"❌ Error: Audio file not found at {audio_file}"

            file_size = os.path.getsize(audio_file)
            logger.info(f"Audio file size: {file_size} bytes ({file_size / 1024:.2f} KB)")

            if file_size == 0:
                logger.error("Audio file is empty (0 bytes)")
                return "❌ Error: Audio file is empty. Recording may have failed."

            # Read audio data
            with open(audio_file, "rb") as f:
                audio_data = f.read()
            logger.info(f"Read {len(audio_data)} bytes from audio file")

        else:
            logger.error(f"Unexpected audio input type: {type(audio_input)}")
            return f"❌ Error: Unexpected audio input type: {type(audio_input)}"

        # Save a copy for debugging
        debug_file = "/tmp/stt_test_debug.webm"
        with open(debug_file, "wb") as f:
            f.write(audio_data)
        logger.info(f"Saved audio copy to {debug_file} for debugging")

        # Call STT service
        logger.info("Calling STT service transcribe_file...")
        result = await stt_service.transcribe_file(audio_file)

        logger.info(f"STT service returned: {result}")

        # Check result
        if result.get('status') == 'complete' and result.get('text'):
            transcript = result['text']
            duration = result.get('duration', 0)
            logger.info(f"✓ SUCCESS! Transcript: {transcript}")
            logger.info(f"✓ Duration: {duration:.2f}s")
            logger.info("=" * 80)
            return f"✅ **Transcription Successful!**\n\n**Transcript:**\n{transcript}\n\n**Duration:** {duration:.2f}s"

        elif result.get('status') == 'failed':
            error = result.get('error', 'Unknown error')
            logger.error(f"✗ STT service returned failure: {error}")
            logger.info("=" * 80)
            return f"❌ **Transcription Failed**\n\n**Error:** {error}\n\n**Debug:** Check console logs for details"

        else:
            logger.error(f"✗ Unexpected result format: {result}")
            logger.info("=" * 80)
            return f"❌ **Unexpected Result**\n\n{result}"

    except Exception as e:
        logger.error(f"✗ TRANSCRIPTION FAILED WITH EXCEPTION: {type(e).__name__}: {str(e)}")
        logger.error(f"Full traceback:\n{traceback.format_exc()}")
        logger.info("=" * 80)
        return f"❌ **Exception Occurred**\n\n**Type:** {type(e).__name__}\n**Message:** {str(e)}\n\n**Debug:** Check console logs for full traceback"


async def check_stt_health():
    """Check STT service health status."""
    logger.info("Checking STT service health...")
    try:
        health = await stt_service.health_check()
        logger.info(f"Health check result: {health}")

        if health['status'] == 'healthy':
            details = "\n".join([f"- {k}: {v}" for k, v in health.items()])
            return f"✅ **STT Service is Healthy**\n\n{details}"
        else:
            details = "\n".join([f"- {k}: {v}" for k, v in health.items()])
            return f"⚠️ **STT Service has issues**\n\n{details}"

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return f"❌ **Health Check Failed**\n\n{str(e)}"


# Create Gradio interface
with gr.Blocks(title="STT Test Page", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🎤 Speech-to-Text Test Page")
    gr.Markdown("""
    This standalone page tests the STT (Speech-to-Text) service in isolation.

    **Instructions:**
    1. Click "Check STT Health" to verify service is ready
    2. Click microphone button to start recording
    3. Speak clearly into your microphone
    4. Click stop when done
    5. Click "Transcribe" to convert speech to text
    """)

    # Health check section
    with gr.Row():
        health_btn = gr.Button("🔍 Check STT Health", variant="secondary")
        health_output = gr.Textbox(
            label="Health Status",
            lines=8,
            interactive=False
        )

    health_btn.click(
        fn=check_stt_health,
        inputs=None,
        outputs=health_output
    )

    gr.Markdown("---")

    # Main transcription section
    gr.Markdown("## 🎙️ Record and Transcribe")

    with gr.Row():
        with gr.Column(scale=1):
            audio_input = gr.Audio(
                sources=["microphone"],
                type="filepath",
                label="Record Audio",
                format="wav"
            )
            transcribe_btn = gr.Button("🎯 Transcribe", variant="primary", size="lg")

        with gr.Column(scale=1):
            transcript_output = gr.Textbox(
                label="Transcript",
                lines=10,
                placeholder="Transcript will appear here after transcription...",
                interactive=False
            )

    transcribe_btn.click(
        fn=transcribe_audio,
        inputs=audio_input,
        outputs=transcript_output
    )

    gr.Markdown("---")

    # File upload option
    gr.Markdown("## 📁 Or Upload Audio File")
    gr.Markdown("Upload a pre-recorded audio file (.wav, .mp3, .webm, etc.)")

    with gr.Row():
        file_input = gr.Audio(
            sources=["upload"],
            type="filepath",
            label="Upload Audio File"
        )
        transcribe_file_btn = gr.Button("🎯 Transcribe File", variant="primary")
        file_output = gr.Textbox(
            label="Transcript",
            lines=10,
            placeholder="Transcript will appear here...",
            interactive=False
        )

    transcribe_file_btn.click(
        fn=transcribe_audio,
        inputs=file_input,
        outputs=file_output
    )

    # Footer with debug info
    gr.Markdown("---")
    gr.Markdown(f"""
    ### 🔧 Debug Info
    - **STT Service:** {"✅ Configured" if stt_service.has_api_key else "❌ Not Configured"}
    - **Model:** {stt_service.model}
    - **Language:** {stt_service.language}
    - **Preprocessing:** {"Enabled" if stt_service.enable_preprocessing else "Disabled"}
    - **Console Logs:** Check terminal for detailed logs
    """)


if __name__ == "__main__":
    logger.info("=" * 80)
    logger.info("Starting STT Test Page...")
    logger.info(f"STT Service Status:")
    logger.info(f"  - API Key: {'Present' if stt_service.has_api_key else 'Missing'}")
    logger.info(f"  - Model: {stt_service.model}")
    logger.info(f"  - Preprocessing: {stt_service.enable_preprocessing}")
    logger.info("=" * 80)
    logger.info("Open http://localhost:7863 in your browser")
    logger.info("=" * 80)

    demo.launch(
        server_name="127.0.0.1",
        server_port=7863,
        share=False
    )
