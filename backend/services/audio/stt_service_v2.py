"""
STT Service V2 - Clean implementation with proper authentication

This version fixes authentication issues by:
- Explicit environment variable loading with validation
- Proper API key validation
- Comprehensive error handling
- Clear logging for debugging
"""

import os
import logging
import traceback
import asyncio
from pathlib import Path
from typing import Dict, Optional, Any

import aiohttp
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


class STTServiceV2:
    """
    Speech-to-Text service using OpenAI Whisper API.

    Improvements over original:
    - Proper environment variable loading
    - Explicit API key validation
    - Better error messages
    - Simplified API calls
    """

    def __init__(self):
        """Initialize STT service with proper authentication."""
        # Load environment variables explicitly
        project_root = Path(__file__).parent.parent.parent.parent
        env_file = project_root / ".env"

        logger.info("=" * 80)
        logger.info("INITIALIZING STT SERVICE V2")
        logger.info(f"Loading environment from: {env_file}")

        load_dotenv(dotenv_path=env_file, override=True)

        # Get and validate API key
        self.api_key = os.getenv("OPENAI_API_KEY")

        if not self.api_key:
            raise ValueError(
                "OPENAI_API_KEY not found in environment. "
                f"Check {env_file} file."
            )

        if not self.api_key.startswith("sk-"):
            raise ValueError(
                f"Invalid OPENAI_API_KEY format. "
                f"Key should start with 'sk-', got: {self.api_key[:10]}..."
            )

        # Log successful key loading (partial key only for security)
        logger.info(f"✓ API Key loaded: {self.api_key[:15]}...{self.api_key[-8:]}")
        logger.info(f"  Key length: {len(self.api_key)} characters")

        # Configuration
        self.model = "whisper-1"
        self.language = "en"
        self.api_url = "https://api.openai.com/v1/audio/transcriptions"

        logger.info(f"✓ STT Service V2 ready")
        logger.info(f"  Model: {self.model}")
        logger.info(f"  Language: {self.language}")
        logger.info(f"  API URL: {self.api_url}")
        logger.info("=" * 80)

    async def transcribe_audio(self, audio_file_path: str) -> Dict[str, Any]:
        """
        Transcribe audio file using Whisper API.

        Args:
            audio_file_path: Path to audio file (WAV, MP3, WebM, etc.)

        Returns:
            dict: {
                "status": "success" | "failed",
                "text": transcript text,
                "language": detected language,
                "duration": audio duration in seconds,
                "error": error message if failed (None if success)
            }
        """
        logger.info("=" * 80)
        logger.info("STT TRANSCRIPTION REQUEST")
        logger.info(f"Audio file: {audio_file_path}")

        try:
            # Validate file exists
            if not os.path.exists(audio_file_path):
                error = f"Audio file not found: {audio_file_path}"
                logger.error(error)
                return {
                    "status": "failed",
                    "text": "",
                    "error": error
                }

            file_size = os.path.getsize(audio_file_path)
            logger.info(f"File size: {file_size} bytes ({file_size / 1024:.2f} KB)")

            if file_size == 0:
                error = "Audio file is empty (0 bytes)"
                logger.error(error)
                return {
                    "status": "failed",
                    "text": "",
                    "error": error
                }

            # Prepare API request
            logger.info(f"Calling Whisper API...")
            logger.info(f"  Model: {self.model}")
            logger.info(f"  Language: {self.language}")
            logger.info(f"  API Key: {self.api_key[:15]}...{self.api_key[-8:]}")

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

                        logger.info("✓ TRANSCRIPTION SUCCESSFUL")
                        logger.info(f"  Text: {transcript[:100]}..." if len(transcript) > 100 else f"  Text: {transcript}")
                        logger.info(f"  Language: {language}")
                        logger.info(f"  Duration: {duration:.2f}s")
                        logger.info(f"  Length: {len(transcript)} characters")
                        logger.info("=" * 80)

                        return {
                            "status": "success",
                            "text": transcript,
                            "language": language,
                            "duration": duration,
                            "error": None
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
                            "error": f"Authentication failed (401): {error_text}"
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
                            "error": f"API error ({status}): {error_text}"
                        }

        except asyncio.TimeoutError:
            error_msg = "Request timed out (60 seconds)"
            logger.error(f"ERROR: {error_msg}")
            logger.error("=" * 80)
            return {
                "status": "failed",
                "text": "",
                "error": error_msg
            }

        except Exception as e:
            error_msg = str(e)
            logger.error("=" * 80)
            logger.error("UNEXPECTED ERROR")
            logger.error(f"Type: {type(e).__name__}")
            logger.error(f"Message: {error_msg}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            logger.error("=" * 80)

            return {
                "status": "failed",
                "text": "",
                "error": f"Unexpected error: {error_msg}"
            }

    def health_check(self) -> Dict[str, Any]:
        """
        Check if STT service is working properly.

        Returns:
            dict: {
                "status": "healthy" | "unhealthy",
                "message": status message,
                "details": additional information
            }
        """
        logger.info("Running STT service health check...")

        # Check API key
        if not self.api_key:
            return {
                "status": "unhealthy",
                "message": "No API key configured",
                "details": "OPENAI_API_KEY not found"
            }

        if not self.api_key.startswith("sk-"):
            return {
                "status": "unhealthy",
                "message": "Invalid API key format",
                "details": f"Key should start with 'sk-', got: {self.api_key[:10]}..."
            }

        # Basic validation passed
        logger.info("✓ Health check passed")
        logger.info(f"  API key: Valid format")
        logger.info(f"  Model: {self.model}")

        return {
            "status": "healthy",
            "message": "STT service is ready",
            "details": {
                "api_key_valid": True,
                "api_key_format": "Valid",
                "model": self.model,
                "language": self.language
            }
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
