"""
STT Service V2 - Hybrid Local/Cloud Implementation

This version supports multiple STT providers with intelligent fallback:
- Local Whisper (faster-whisper) - Primary, zero cost, private
- OpenAI Whisper API - Fallback for reliability
- Configurable via environment variables
- Drop-in replacement for existing code

Features:
- Zero API costs when using local mode
- Automatic fallback to OpenAI if local fails
- Same interface as before (backward compatible)
- GPU acceleration support for local transcription
- Comprehensive logging and error handling
"""

import os
import logging
import traceback
import asyncio
from pathlib import Path
from typing import Dict, Optional, Any

import aiohttp
from dotenv import load_dotenv

# Import local Whisper service
try:
    from backend.services.audio.local_whisper_service import LocalWhisperService
    LOCAL_WHISPER_AVAILABLE = True
except ImportError:
    LOCAL_WHISPER_AVAILABLE = False
    logging.warning("LocalWhisperService not available. Only OpenAI API will work.")

logger = logging.getLogger(__name__)


class STTServiceV2:
    """
    Hybrid Speech-to-Text service with local and cloud support.

    Supports three modes:
    - local: Use faster-whisper locally (zero cost, private)
    - openai: Use OpenAI Whisper API (reliable, costs money)
    - hybrid: Try local first, fallback to OpenAI (recommended)

    Configuration via environment variables:
    - STT_PROVIDER: local, openai, or hybrid (default: local)
    - STT_FALLBACK_ENABLED: Enable fallback on errors (default: true)
    - WHISPER_MODEL_SIZE: Model size for local (default: base)
    - WHISPER_DEVICE: cuda or cpu (default: auto-detect)
    - OPENAI_API_KEY: Required for openai/hybrid modes

    Backward Compatible:
    - Same interface as before (transcribe_audio method)
    - Returns same response format
    - Drop-in replacement for existing code
    """

    def __init__(self):
        """Initialize STT service with provider selection."""
        # Load environment variables explicitly
        project_root = Path(__file__).parent.parent.parent.parent
        env_file = project_root / ".env"

        logger.info("=" * 80)
        logger.info("INITIALIZING STT SERVICE V2 - HYBRID EDITION")
        logger.info(f"Loading environment from: {env_file}")

        load_dotenv(dotenv_path=env_file, override=True)

        # Get configuration
        self.provider = os.getenv("STT_PROVIDER", "local").lower()
        self.fallback_enabled = os.getenv("STT_FALLBACK_ENABLED", "true").lower() == "true"

        logger.info(f"Configuration:")
        logger.info(f"  Provider: {self.provider}")
        logger.info(f"  Fallback enabled: {self.fallback_enabled}")

        # Initialize local Whisper if needed
        self.local_whisper = None
        if self.provider in ["local", "hybrid"]:
            if not LOCAL_WHISPER_AVAILABLE:
                logger.warning("Local Whisper not available, will use OpenAI only")
                if self.provider == "local":
                    logger.error("Provider is 'local' but LocalWhisperService not available!")
                    logger.error("Install with: pip install -r requirements-whisper.txt")
                self.provider = "openai"  # Force fallback
            else:
                try:
                    model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
                    device = os.getenv("WHISPER_DEVICE", "auto")
                    compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "auto")
                    language = os.getenv("WHISPER_LANGUAGE", "en")

                    logger.info(f"Initializing Local Whisper:")
                    logger.info(f"  Model: {model_size}")
                    logger.info(f"  Device: {device}")
                    logger.info(f"  Compute type: {compute_type}")
                    logger.info(f"  Language: {language}")

                    self.local_whisper = LocalWhisperService(
                        model_size=model_size,
                        device=device,
                        compute_type=compute_type,
                        language=language
                    )
                    logger.info("✓ Local Whisper initialized")
                except Exception as e:
                    logger.error(f"Failed to initialize Local Whisper: {e}")
                    logger.error(f"Traceback: {traceback.format_exc()}")
                    if self.provider == "local":
                        raise
                    else:
                        logger.warning("Continuing with OpenAI only")
                        self.provider = "openai"

        # Initialize OpenAI if needed
        self.api_key = None
        self.model = "whisper-1"
        self.language = "en"
        self.api_url = "https://api.openai.com/v1/audio/transcriptions"

        if self.provider in ["openai", "hybrid"] or self.fallback_enabled:
            logger.info("Initializing OpenAI Whisper API for fallback/primary:")

            self.api_key = os.getenv("OPENAI_API_KEY")

            if not self.api_key:
                if self.provider == "openai":
                    raise ValueError(
                        "OPENAI_API_KEY not found in environment. "
                        f"Required for provider=openai. Check {env_file} file."
                    )
                else:
                    logger.warning("OPENAI_API_KEY not found - fallback will not work")
                    self.fallback_enabled = False
            elif not self.api_key.startswith("sk-"):
                if self.provider == "openai":
                    raise ValueError(
                        f"Invalid OPENAI_API_KEY format. "
                        f"Key should start with 'sk-', got: {self.api_key[:10]}..."
                    )
                else:
                    logger.warning(f"Invalid OPENAI_API_KEY format - fallback will not work")
                    self.fallback_enabled = False
            else:
                logger.info(f"  ✓ API Key loaded: {self.api_key[:15]}...{self.api_key[-8:]}")
                logger.info(f"  Key length: {len(self.api_key)} characters")
                logger.info(f"  Model: {self.model}")
                logger.info(f"  API URL: {self.api_url}")

        # Summary
        logger.info("=" * 80)
        logger.info("STT SERVICE V2 READY")
        logger.info(f"  Primary provider: {self.provider}")
        logger.info(f"  Local Whisper: {'✓ Available' if self.local_whisper else '✗ Not available'}")
        logger.info(f"  OpenAI API: {'✓ Available' if self.api_key else '✗ Not available'}")
        logger.info(f"  Fallback: {'✓ Enabled' if self.fallback_enabled else '✗ Disabled'}")
        logger.info("=" * 80)

    async def transcribe_audio(self, audio_file_path: str) -> Dict[str, Any]:
        """
        Transcribe audio file using configured provider (local/OpenAI/hybrid).

        This method now supports multiple providers with intelligent fallback:
        - local: Use faster-whisper locally
        - openai: Use OpenAI Whisper API
        - hybrid: Try local first, fallback to OpenAI on error

        Args:
            audio_file_path: Path to audio file (WAV, MP3, WebM, etc.)

        Returns:
            dict: {
                "status": "success" | "failed",
                "text": transcript text,
                "language": detected language,
                "duration": audio duration in seconds,
                "error": error message if failed (None if success),
                "provider": provider used ("local_whisper" or "openai_api")
            }

        Backward Compatible:
        - Returns same format as before
        - "provider" field is new but optional (won't break existing code)
        """
        logger.info("=" * 80)
        logger.info("STT TRANSCRIPTION REQUEST - HYBRID EDITION")
        logger.info(f"Audio file: {audio_file_path}")
        logger.info(f"Configured provider: {self.provider}")

        try:
            # Validate file exists
            if not os.path.exists(audio_file_path):
                error = f"Audio file not found: {audio_file_path}"
                logger.error(error)
                return {
                    "status": "failed",
                    "text": "",
                    "error": error,
                    "provider": "none"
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
                    "provider": "none"
                }

            # Try local Whisper first (if configured)
            if self.provider in ["local", "hybrid"] and self.local_whisper:
                logger.info("=" * 80)
                logger.info("ATTEMPTING LOCAL WHISPER TRANSCRIPTION")
                logger.info("=" * 80)

                try:
                    result = await self.local_whisper.transcribe_audio(audio_file_path)

                    if result["status"] == "success" and result.get("text"):
                        logger.info("=" * 80)
                        logger.info("✓✓✓ LOCAL WHISPER SUCCEEDED ✓✓✓")
                        logger.info(f"  Transcript: {len(result['text'])} characters")
                        logger.info(f"  Provider: LOCAL WHISPER (zero cost!)")
                        logger.info("=" * 80)
                        return result  # Success! Return local result
                    else:
                        logger.warning("Local Whisper returned empty or failed result")
                        if self.provider == "local" and not self.fallback_enabled:
                            # Local only mode, no fallback
                            logger.error("Provider is 'local' only - no fallback available")
                            return result

                except Exception as e:
                    logger.error(f"Local Whisper error: {e}")
                    logger.error(f"Traceback: {traceback.format_exc()}")

                    if self.provider == "local" and not self.fallback_enabled:
                        # Local only mode, no fallback
                        logger.error("Provider is 'local' only - no fallback available")
                        return {
                            "status": "failed",
                            "text": "",
                            "error": f"Local Whisper failed: {str(e)}",
                            "provider": "local_whisper"
                        }

                # If we get here, local failed and fallback is enabled
                logger.warning("=" * 80)
                logger.warning("⚠️  LOCAL WHISPER FAILED - ATTEMPTING OPENAI FALLBACK")
                logger.warning("=" * 80)

            # Use OpenAI API (either primary or fallback)
            if not self.api_key:
                error = "OpenAI API key not available and local Whisper failed/unavailable"
                logger.error(error)
                return {
                    "status": "failed",
                    "text": "",
                    "error": error,
                    "provider": "none"
                }

            logger.info("=" * 80)
            logger.info("USING OPENAI WHISPER API")
            logger.info(f"  Model: {self.model}")
            logger.info(f"  Language: {self.language}")
            logger.info(f"  API Key: {self.api_key[:15]}...{self.api_key[-8:]}")
            logger.info("=" * 80)

            # Read audio file
            with open(audio_file_path, "rb") as f:
                audio_data = f.read()

            # Create form data
            form = aiohttp.FormData()
            form.add_field('file', audio_data,
                          filename=os.path.basename(audio_file_path),
                          content_type='audio/wav')
            form.add_field('model', self.model)
            form.add_field('language', self.language)
            form.add_field('response_format', 'verbose_json')

            # Make API request
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.api_url,
                    headers=headers,
                    data=form,
                    timeout=aiohttp.ClientTimeout(total=60)
                ) as response:

                    status = response.status
                    logger.info(f"API Response Status: {status}")

                    if status == 200:
                        # Success!
                        result = await response.json()
                        transcript = result.get('text', '')
                        language = result.get('language', self.language)
                        duration = result.get('duration', 0.0)

                        logger.info("=" * 80)
                        logger.info("✓ OPENAI WHISPER TRANSCRIPTION SUCCESSFUL")
                        logger.info(f"  Text: {transcript[:100]}..." if len(transcript) > 100 else f"  Text: {transcript}")
                        logger.info(f"  Language: {language}")
                        logger.info(f"  Duration: {duration:.2f}s")
                        logger.info(f"  Length: {len(transcript)} characters")
                        logger.info(f"  Provider: OPENAI API (costs apply)")
                        logger.info("=" * 80)

                        return {
                            "status": "success",
                            "text": transcript,
                            "language": language,
                            "duration": duration,
                            "error": None,
                            "provider": "openai_api"
                        }

                    elif status == 401:
                        # Authentication error
                        error_text = await response.text()
                        logger.error("=" * 80)
                        logger.error("AUTHENTICATION ERROR (401)")
                        logger.error(f"API Key used: {self.api_key[:15]}...{self.api_key[-8:]}")
                        logger.error(f"Response: {error_text}")
                        logger.error("")
                        logger.error("POSSIBLE CAUSES:")
                        logger.error("1. API key is invalid or expired")
                        logger.error("2. API key lacks permissions for Whisper API")
                        logger.error("3. OpenAI account has no credits/billing")
                        logger.error("")
                        logger.error("ACTIONS:")
                        logger.error("1. Verify API key at: https://platform.openai.com/api-keys")
                        logger.error("2. Check account billing/credits")
                        logger.error("3. Regenerate API key if needed")
                        logger.error("=" * 80)

                        return {
                            "status": "failed",
                            "text": "",
                            "error": f"Authentication failed (401): {error_text}",
                            "provider": "openai_api"
                        }

                    else:
                        # Other error
                        error_text = await response.text()
                        logger.error("=" * 80)
                        logger.error(f"API ERROR ({status})")
                        logger.error(f"Response: {error_text}")
                        logger.error("=" * 80)

                        return {
                            "status": "failed",
                            "text": "",
                            "error": f"API error ({status}): {error_text}",
                            "provider": "openai_api"
                        }

        except asyncio.TimeoutError:
            error_msg = "Request timed out (60 seconds)"
            logger.error(f"ERROR: {error_msg}")
            logger.error("=" * 80)
            return {
                "status": "failed",
                "text": "",
                "error": error_msg,
                "provider": "openai_api"
            }

        except Exception as e:
            error_msg = str(e)
            logger.error("=" * 80)
            logger.error("UNEXPECTED STT ERROR")
            logger.error(f"Type: {type(e).__name__}")
            logger.error(f"Message: {error_msg}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            logger.error("=" * 80)

            return {
                "status": "failed",
                "text": "",
                "error": f"Unexpected error: {error_msg}",
                "provider": "unknown"
            }

    def health_check(self) -> Dict[str, Any]:
        """
        Check if STT service is working properly (hybrid edition).

        Returns:
            dict: {
                "status": "healthy" | "unhealthy",
                "message": status message,
                "details": additional information
            }
        """
        logger.info("Running STT service health check (hybrid)...")

        details = {
            "provider": self.provider,
            "fallback_enabled": self.fallback_enabled,
            "local_whisper_available": self.local_whisper is not None,
            "openai_api_available": self.api_key is not None
        }

        # Check if at least one provider is available
        if self.provider == "local":
            if not self.local_whisper:
                return {
                    "status": "unhealthy",
                    "message": "Local Whisper configured but not available",
                    "details": details
                }
            # Local health check
            if self.local_whisper:
                local_health = self.local_whisper.health_check()
                details["local_whisper_status"] = local_health["status"]
                if local_health["status"] != "healthy":
                    return {
                        "status": "unhealthy",
                        "message": "Local Whisper not healthy",
                        "details": details
                    }

        elif self.provider == "openai":
            if not self.api_key:
                return {
                    "status": "unhealthy",
                    "message": "OpenAI configured but API key not found",
                    "details": details
                }
            if not self.api_key.startswith("sk-"):
                return {
                    "status": "unhealthy",
                    "message": "Invalid OpenAI API key format",
                    "details": details
                }
            details["openai_api_key_valid"] = True

        elif self.provider == "hybrid":
            # At least one should be available
            if not self.local_whisper and not self.api_key:
                return {
                    "status": "unhealthy",
                    "message": "Hybrid mode requires at least one provider",
                    "details": details
                }

            # Check both if available
            if self.local_whisper:
                local_health = self.local_whisper.health_check()
                details["local_whisper_status"] = local_health["status"]

            if self.api_key:
                details["openai_api_key_valid"] = self.api_key.startswith("sk-")

        # All checks passed
        logger.info("✓ Health check passed")
        logger.info(f"  Provider: {self.provider}")
        logger.info(f"  Local Whisper: {'✓' if self.local_whisper else '✗'}")
        logger.info(f"  OpenAI API: {'✓' if self.api_key else '✗'}")

        return {
            "status": "healthy",
            "message": f"STT service ready (provider: {self.provider})",
            "details": details
        }


# Convenience function for quick testing
async def test_stt_service():
    """Test STT service with a dummy request."""
    try:
        stt = STTServiceV2()
        health = stt.health_check()
        print(f"Health check: {health}")
        return health["status"] == "healthy"
    except Exception as e:
        print(f"Test failed: {e}")
        return False


if __name__ == "__main__":
    # Test if run directly
    import asyncio
    result = asyncio.run(test_stt_service())
    print(f"Test result: {'✓ PASS' if result else '✗ FAIL'}")
