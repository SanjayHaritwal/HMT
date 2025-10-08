"""
Local Whisper Service - Production Implementation

Uses faster-whisper for local speech-to-text transcription.

Key Features:
- 4x faster than openai-whisper
- Same accuracy as OpenAI API
- Zero API costs
- Complete privacy (audio stays local)
- GPU acceleration support
- Automatic device detection (CUDA/CPU)

Based on proven implementation from tests/test_local_whisper_stt.py
"""

import os
import logging
import time
import traceback
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import tempfile

logger = logging.getLogger(__name__)

# Import faster-whisper (will check at init)
try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    FASTER_WHISPER_AVAILABLE = False
    logger.warning("faster-whisper not installed. Run: pip install -r requirements-whisper.txt")

# Import torch for GPU detection
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch not installed. GPU acceleration will not be available.")


class LocalWhisperService:
    """
    Local Whisper speech-to-text service using faster-whisper.

    This service provides an alternative to OpenAI's Whisper API by running
    the Whisper model locally. It's designed to be a drop-in replacement
    with the same interface as OpenAI-based services.

    Performance:
    - CPU: 4-8x faster than real-time (base model)
    - GPU: 20-30x faster than real-time (large model)

    Models:
    - tiny: 75MB, ~70% accuracy, 16x speed (testing only)
    - base: 142MB, ~75% accuracy, 8x speed (recommended for production CPU)
    - small: 466MB, ~80% accuracy, 4x speed
    - medium: 1.5GB, ~85% accuracy, 2x speed
    - large-v3: 2.9GB, ~90% accuracy, 1x speed CPU, 30x GPU (best accuracy)
    """

    def __init__(
        self,
        model_size: str = "base",
        device: str = "auto",
        compute_type: str = "auto",
        language: str = "en"
    ):
        """
        Initialize Local Whisper service.

        Args:
            model_size: Whisper model size (tiny, base, small, medium, large-v3)
            device: Processing device (auto, cuda, cpu)
            compute_type: Computation precision (auto, float16, int8)
            language: Target language code (en, es, fr, etc. or None for auto-detect)
        """
        logger.info("=" * 80)
        logger.info("INITIALIZING LOCAL WHISPER SERVICE")
        logger.info(f"Model size: {model_size}")
        logger.info(f"Device: {device}")
        logger.info(f"Compute type: {compute_type}")
        logger.info(f"Language: {language}")

        # Check if faster-whisper is available
        if not FASTER_WHISPER_AVAILABLE:
            raise ImportError(
                "faster-whisper is not installed. "
                "Install with: pip install -r requirements-whisper.txt"
            )

        self.model_size = model_size
        self.language = language if language != "auto" else None
        self.model = None
        self._model_loaded = False

        # Auto-detect device if needed
        if device == "auto":
            if TORCH_AVAILABLE and torch.cuda.is_available():
                self.device = "cuda"
                logger.info("✓ GPU (CUDA) detected - will use GPU acceleration")
            else:
                self.device = "cpu"
                logger.info("ℹ No GPU detected - will use CPU")
        else:
            self.device = device

        # Auto-detect compute type based on device
        if compute_type == "auto":
            if self.device == "cuda":
                self.compute_type = "float16"
                logger.info("✓ Using float16 precision for GPU")
            else:
                self.compute_type = "int8"
                logger.info("✓ Using int8 precision for CPU")
        else:
            self.compute_type = compute_type

        # Model cache directory (Hugging Face default)
        self.cache_dir = str(Path.home() / ".cache" / "huggingface" / "hub")

        logger.info(f"Final configuration:")
        logger.info(f"  Model: {self.model_size}")
        logger.info(f"  Device: {self.device}")
        logger.info(f"  Compute type: {self.compute_type}")
        logger.info(f"  Language: {self.language or 'auto-detect'}")
        logger.info(f"  Cache dir: {self.cache_dir}")
        logger.info("=" * 80)

    def load_model(self) -> bool:
        """
        Load the Whisper model into memory.

        Returns:
            bool: True if model loaded successfully, False otherwise
        """
        if self._model_loaded and self.model is not None:
            logger.info("Model already loaded, skipping reload")
            return True

        try:
            logger.info("=" * 80)
            logger.info("LOADING WHISPER MODEL")
            logger.info(f"Model: {self.model_size}")
            logger.info(f"Device: {self.device}")
            logger.info(f"This may take a few seconds on first run...")
            logger.info(f"(Models are cached to: {self.cache_dir})")

            start_time = time.time()

            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
                download_root=self.cache_dir
            )

            load_time = time.time() - start_time
            self._model_loaded = True

            logger.info(f"✓ Model loaded successfully in {load_time:.2f}s")
            logger.info("=" * 80)

            return True

        except Exception as e:
            logger.error("=" * 80)
            logger.error("MODEL LOADING FAILED")
            logger.error(f"Error: {str(e)}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            logger.error("=" * 80)
            self._model_loaded = False
            return False

    async def transcribe_audio(self, audio_file_path: str) -> Dict[str, Any]:
        """
        Transcribe audio file using local Whisper model.

        This method provides the same interface as OpenAI-based STT services,
        making it a drop-in replacement.

        Args:
            audio_file_path: Path to audio file (WAV, MP3, WebM, M4A, etc.)

        Returns:
            dict: {
                "status": "success" | "failed",
                "text": transcript text,
                "language": detected language,
                "duration": audio duration in seconds,
                "error": error message if failed (None if success),
                "provider": "local_whisper",
                "model": model size used,
                "device": device used (cpu/cuda),
                "transcription_time": time taken in seconds
            }
        """
        logger.info("=" * 80)
        logger.info("LOCAL WHISPER TRANSCRIPTION REQUEST")
        logger.info(f"Audio file: {audio_file_path}")

        try:
            # Validate file exists
            if not os.path.exists(audio_file_path):
                error = f"Audio file not found: {audio_file_path}"
                logger.error(error)
                return {
                    "status": "failed",
                    "text": "",
                    "error": error,
                    "provider": "local_whisper"
                }

            file_size = os.path.getsize(audio_file_path)
            logger.info(f"File size: {file_size} bytes ({file_size / 1024:.2f} KB)")

            if file_size == 0:
                error = "Audio file is empty (0 bytes)"
                logger.error(error)
                return {
                    "status": "failed",
                    "text": "",
                    "error": error,
                    "provider": "local_whisper"
                }

            if file_size < 100:
                logger.warning(f"Audio file very small ({file_size} bytes) - may not contain speech")

            # Load model if not already loaded
            if not self._model_loaded:
                logger.info("Model not loaded yet, loading now...")
                if not self.load_model():
                    return {
                        "status": "failed",
                        "text": "",
                        "error": "Failed to load Whisper model",
                        "provider": "local_whisper"
                    }

            # Transcribe
            logger.info(f"Transcribing with local Whisper...")
            logger.info(f"  Model: {self.model_size}")
            logger.info(f"  Device: {self.device}")
            logger.info(f"  Language: {self.language or 'auto-detect'}")

            start_time = time.time()

            segments, info = self.model.transcribe(
                str(audio_file_path),
                language=self.language,
                beam_size=5,
                vad_filter=True,  # Voice Activity Detection - filters silence
                vad_parameters=dict(min_silence_duration_ms=500)
            )

            # Collect all segments
            transcript_parts = []
            for segment in segments:
                transcript_parts.append(segment.text.strip())

            transcript = " ".join(transcript_parts).strip()
            transcription_time = time.time() - start_time

            # Get audio duration and detected language
            audio_duration = info.duration
            detected_language = info.language
            language_probability = info.language_probability

            # Calculate performance metric
            real_time_factor = audio_duration / transcription_time if transcription_time > 0 else 0

            logger.info("=" * 80)
            logger.info("✓ LOCAL WHISPER TRANSCRIPTION SUCCESSFUL")
            logger.info(f"  Text: {transcript[:100]}..." if len(transcript) > 100 else f"  Text: {transcript}")
            logger.info(f"  Length: {len(transcript)} characters")
            logger.info(f"  Audio duration: {audio_duration:.2f}s")
            logger.info(f"  Transcription time: {transcription_time:.2f}s")
            logger.info(f"  Performance: {real_time_factor:.1f}x faster than real-time")
            logger.info(f"  Language: {detected_language} (probability: {language_probability:.2f})")
            logger.info(f"  Model: {self.model_size}")
            logger.info(f"  Device: {self.device}")
            logger.info("=" * 80)

            return {
                "status": "success",
                "text": transcript,
                "language": detected_language,
                "duration": audio_duration,
                "error": None,
                "provider": "local_whisper",
                "model": self.model_size,
                "device": self.device,
                "transcription_time": transcription_time,
                "real_time_factor": real_time_factor,
                "language_probability": language_probability
            }

        except Exception as e:
            error_msg = str(e)
            logger.error("=" * 80)
            logger.error("LOCAL WHISPER TRANSCRIPTION FAILED")
            logger.error(f"Type: {type(e).__name__}")
            logger.error(f"Message: {error_msg}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            logger.error("=" * 80)

            return {
                "status": "failed",
                "text": "",
                "error": f"Transcription error: {error_msg}",
                "provider": "local_whisper"
            }

    def health_check(self) -> Dict[str, Any]:
        """
        Check if local Whisper service is working properly.

        Returns:
            dict: {
                "status": "healthy" | "unhealthy",
                "message": status message,
                "details": additional information
            }
        """
        logger.info("Running Local Whisper health check...")

        # Check faster-whisper availability
        if not FASTER_WHISPER_AVAILABLE:
            return {
                "status": "unhealthy",
                "message": "faster-whisper not installed",
                "details": "Run: pip install -r requirements-whisper.txt"
            }

        # Check model loading
        try:
            if not self._model_loaded:
                self.load_model()

            if not self._model_loaded:
                return {
                    "status": "unhealthy",
                    "message": "Model failed to load",
                    "details": f"Could not load {self.model_size} model"
                }

            logger.info("✓ Health check passed")
            logger.info(f"  Model: {self.model_size} loaded")
            logger.info(f"  Device: {self.device}")

            return {
                "status": "healthy",
                "message": "Local Whisper service is ready",
                "details": {
                    "model_loaded": True,
                    "model_size": self.model_size,
                    "device": self.device,
                    "compute_type": self.compute_type,
                    "language": self.language or "auto-detect"
                }
            }

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "message": f"Health check error: {str(e)}",
                "details": traceback.format_exc()
            }

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the loaded model.

        Returns:
            dict: Model configuration and status
        """
        return {
            "model_size": self.model_size,
            "device": self.device,
            "compute_type": self.compute_type,
            "language": self.language or "auto-detect",
            "model_loaded": self._model_loaded,
            "cache_dir": self.cache_dir,
            "faster_whisper_available": FASTER_WHISPER_AVAILABLE,
            "torch_available": TORCH_AVAILABLE,
            "cuda_available": TORCH_AVAILABLE and torch.cuda.is_available()
        }


# Convenience function for testing
async def test_local_whisper():
    """Test Local Whisper service."""
    try:
        print("Testing Local Whisper Service...")
        service = LocalWhisperService(model_size="base", device="auto")
        health = service.health_check()
        print(f"Health check: {health}")
        return health["status"] == "healthy"
    except Exception as e:
        print(f"Test failed: {e}")
        return False


if __name__ == "__main__":
    # Test if run directly
    import asyncio
    result = asyncio.run(test_local_whisper())
    print(f"Test result: {'✓ PASS' if result else '✗ FAIL'}")
