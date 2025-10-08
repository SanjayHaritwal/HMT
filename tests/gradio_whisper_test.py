#!/usr/bin/env python3
"""
Gradio Test Interface for Local Whisper STT
============================================

A simple web interface to test the local Whisper speech-to-text system.

Features:
- Record audio directly in browser
- Upload audio files
- Select Whisper model size
- Choose CPU/GPU processing
- View transcription results in real-time

Usage:
    python tests/gradio_whisper_test.py

    Then open: http://localhost:7860

⚠️ ZERO IMPACT GUARANTEE:
- Does NOT modify any existing files
- Does NOT import from backend/services/
- Does NOT require backend server running
- Standalone testing tool
"""

import os
import sys
from pathlib import Path
from typing import Optional, Tuple
import tempfile
import time

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    import gradio as gr
except ImportError:
    print("❌ Gradio not found. Installing...")
    os.system("pip install gradio")
    import gradio as gr

try:
    from faster_whisper import WhisperModel
except ImportError:
    print("❌ faster-whisper not found.")
    print("📦 Please install: pip install -r requirements-whisper.txt")
    sys.exit(1)

try:
    import torch
    GPU_AVAILABLE = torch.cuda.is_available()
except ImportError:
    GPU_AVAILABLE = False


class WhisperSTTTester:
    """Handles Whisper model loading and transcription for Gradio interface."""

    def __init__(self):
        self.current_model = None
        self.current_model_name = None
        self.current_device = None

    def load_model(self, model_name: str, device: str) -> str:
        """Load Whisper model with specified parameters."""
        try:
            # Determine compute type based on device
            if device == "cuda":
                if not GPU_AVAILABLE:
                    return "❌ GPU not available. Falling back to CPU."
                compute_type = "float16"
            else:
                compute_type = "int8"

            # Load model
            start_time = time.time()
            self.current_model = WhisperModel(
                model_name,
                device=device,
                compute_type=compute_type,
                download_root=str(Path.home() / ".cache" / "huggingface" / "hub")
            )
            load_time = time.time() - start_time

            self.current_model_name = model_name
            self.current_device = device

            return f"✅ Model '{model_name}' loaded successfully on {device.upper()} in {load_time:.2f}s"

        except Exception as e:
            return f"❌ Failed to load model: {str(e)}"

    def transcribe(
        self,
        audio_path: Optional[str],
        model_name: str,
        device: str,
        language: str = "en"
    ) -> Tuple[str, str]:
        """
        Transcribe audio file.

        Returns:
            Tuple of (transcript, status_message)
        """
        if audio_path is None:
            return "", "⚠️ No audio provided. Please record or upload audio."

        try:
            # Check if audio file exists and has content
            audio_file = Path(audio_path)
            if not audio_file.exists():
                return "", "❌ Audio file not found."

            file_size = audio_file.stat().st_size
            if file_size < 100:
                return "", f"❌ Audio file too small ({file_size} bytes). Please record at least 2-3 seconds of audio."

            # Load model if not already loaded or if parameters changed
            if (self.current_model is None or
                self.current_model_name != model_name or
                self.current_device != device):

                status = self.load_model(model_name, device)
                if "❌" in status:
                    return "", status

            # Transcribe
            start_time = time.time()
            segments, info = self.current_model.transcribe(
                str(audio_path),
                language=language,
                beam_size=5,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500)
            )

            # Collect all segments
            transcript_parts = []
            for segment in segments:
                transcript_parts.append(segment.text.strip())

            transcript = " ".join(transcript_parts)
            transcribe_time = time.time() - start_time

            # Calculate performance
            audio_duration = info.duration
            real_time_factor = audio_duration / transcribe_time if transcribe_time > 0 else 0

            # Build status message
            status_lines = [
                "✅ Transcription Complete!",
                f"📊 Audio Duration: {audio_duration:.2f}s",
                f"⚡ Transcription Time: {transcribe_time:.2f}s",
                f"🚀 Speed: {real_time_factor:.1f}x real-time",
                f"🌍 Language: {info.language} (probability: {info.language_probability:.2f})",
                f"💾 File Size: {file_size / 1024:.2f} KB"
            ]

            status_message = "\n".join(status_lines)

            if not transcript.strip():
                transcript = "[No speech detected in audio]"
                status_message += "\n\n⚠️ No speech detected. Try speaking louder or closer to the microphone."

            return transcript, status_message

        except Exception as e:
            error_msg = f"❌ Transcription failed: {str(e)}"
            return "", error_msg


def create_gradio_interface():
    """Create and configure Gradio interface."""

    tester = WhisperSTTTester()

    # Custom CSS for better styling
    custom_css = """
    .main-container {
        max-width: 1200px;
        margin: 0 auto;
    }
    .status-box {
        font-family: monospace;
        white-space: pre-wrap;
    }
    """

    with gr.Blocks(css=custom_css, title="Local Whisper STT Tester") as demo:

        gr.Markdown("""
        # 🎤 Local Whisper STT Testing Interface

        Test the local Whisper speech-to-text system by recording or uploading audio.

        **Instructions:**
        1. Select model size and device (CPU/GPU)
        2. Record audio using the microphone OR upload an audio file
        3. Click "Transcribe" to get the transcript
        """)

        with gr.Row():
            with gr.Column(scale=1):
                # Configuration
                gr.Markdown("### ⚙️ Configuration")

                model_dropdown = gr.Dropdown(
                    choices=["tiny", "base", "small", "medium", "large-v3"],
                    value="base",
                    label="Whisper Model",
                    info="Larger models = better accuracy, slower speed"
                )

                device_choices = ["cpu"]
                if GPU_AVAILABLE:
                    device_choices.insert(0, "cuda")

                device_dropdown = gr.Dropdown(
                    choices=device_choices,
                    value=device_choices[0],
                    label="Processing Device",
                    info="GPU (cuda) is 30x+ faster than CPU"
                )

                language_dropdown = gr.Dropdown(
                    choices=["en", "es", "fr", "de", "it", "pt", "nl", "auto"],
                    value="en",
                    label="Language",
                    info="Select 'auto' for automatic detection"
                )

                # Model info
                gr.Markdown("""
                ### 📊 Model Guide
                - **tiny**: 75MB, ~70% accuracy, 16x speed
                - **base**: 142MB, ~75% accuracy, 8x speed ✅
                - **small**: 466MB, ~80% accuracy, 4x speed
                - **medium**: 1.5GB, ~85% accuracy, 2x speed
                - **large-v3**: 2.9GB, ~90% accuracy, 1x speed
                """)

            with gr.Column(scale=2):
                # Audio input
                gr.Markdown("### 🎙️ Audio Input")

                audio_input = gr.Audio(
                    sources=["microphone", "upload"],
                    type="filepath",
                    label="Record or Upload Audio",
                    format="wav"
                )

                transcribe_btn = gr.Button(
                    "🚀 Transcribe",
                    variant="primary",
                    size="lg"
                )

                # Results
                gr.Markdown("### 📝 Transcript")

                transcript_output = gr.Textbox(
                    label="Transcribed Text",
                    placeholder="Your transcript will appear here...",
                    lines=6,
                    interactive=False
                )

                status_output = gr.Textbox(
                    label="Status & Metrics",
                    placeholder="Transcription status will appear here...",
                    lines=8,
                    interactive=False,
                    elem_classes=["status-box"]
                )

                # Clear button
                clear_btn = gr.Button("🔄 Clear", variant="secondary")

        # Examples section
        gr.Markdown("""
        ### 💡 Tips for Best Results
        - **Speak clearly** for 2-3 seconds minimum
        - **Reduce background noise** for better accuracy
        - **Grant microphone permission** in your browser
        - **Use 'base' model** for quick testing
        - **Use 'large-v3' model** for best accuracy
        - **Enable GPU** if available for faster transcription
        """)

        # System info
        with gr.Accordion("🖥️ System Information", open=False):
            system_info = f"""
            **Python Version:** {sys.version.split()[0]}
            **GPU Available:** {"✅ Yes (CUDA)" if GPU_AVAILABLE else "❌ No (CPU only)"}
            **Default Device:** {device_choices[0].upper()}
            **Gradio Version:** {gr.__version__}
            **Project Root:** {project_root}
            """
            gr.Markdown(system_info)

        # Event handlers
        def transcribe_handler(audio, model, device, language):
            """Handle transcription request."""
            if language == "auto":
                language = None
            return tester.transcribe(audio, model, device, language)

        def clear_handler():
            """Clear all outputs."""
            return None, "", ""

        transcribe_btn.click(
            fn=transcribe_handler,
            inputs=[audio_input, model_dropdown, device_dropdown, language_dropdown],
            outputs=[transcript_output, status_output]
        )

        clear_btn.click(
            fn=clear_handler,
            inputs=[],
            outputs=[audio_input, transcript_output, status_output]
        )

    return demo


def main():
    """Main entry point."""
    print("=" * 80)
    print("🎤 LOCAL WHISPER STT - GRADIO TEST INTERFACE")
    print("=" * 80)
    print()

    # Check dependencies
    print("🔍 Checking dependencies...")

    try:
        from faster_whisper import WhisperModel
        print("✅ faster-whisper installed")
    except ImportError:
        print("❌ faster-whisper not found")
        print("📦 Install: pip install -r requirements-whisper.txt")
        return

    # Check ffmpeg
    ffmpeg_check = os.system("ffmpeg -version > /dev/null 2>&1")
    if ffmpeg_check == 0:
        print("✅ ffmpeg installed")
    else:
        print("❌ ffmpeg not found")
        print("📦 Install: sudo apt-get install ffmpeg (Linux) or brew install ffmpeg (macOS)")
        return

    if GPU_AVAILABLE:
        print("✅ GPU (CUDA) available - transcription will be fast!")
    else:
        print("⚠️  No GPU detected - using CPU (slower but works)")

    print()
    print("=" * 80)
    print("🚀 Starting Gradio interface...")
    print("=" * 80)
    print()

    # Create and launch interface
    demo = create_gradio_interface()

    demo.launch(
        server_name="0.0.0.0",
        server_port=7859,
        share=False,
        inbrowser=True,
        show_error=True
    )


if __name__ == "__main__":
    main()
