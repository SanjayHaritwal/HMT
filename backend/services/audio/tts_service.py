"""
Text-to-Speech Service with ElevenLabs integration.

This module provides TTS capabilities using ElevenLabs API with fallback
to browser-based TTS. Features include:
- High-quality voice synthesis with ElevenLabs
- Support for Indian English and other voices
- Audio caching to reduce API costs
- Async support for non-blocking generation
- Graceful fallback handling
"""

import os
import logging
import hashlib
import json
from typing import Optional, Dict, Any, List
from pathlib import Path
from datetime import datetime, timedelta

import aiohttp
import aiofiles
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)


logger = logging.getLogger(__name__)


class TTSError(Exception):
    """Base exception for TTS errors."""
    pass


class TTSAPIError(TTSError):
    """Exception for TTS API-related errors."""
    pass


class TTSService:
    """
    Text-to-Speech service with ElevenLabs integration.

    Features:
    - ElevenLabs API integration with high-quality voices
    - Audio caching to reduce API calls and costs
    - Async support for non-blocking generation
    - Fallback to browser TTS if API fails
    - Configurable voice selection

    Attributes:
        api_key: ElevenLabs API key
        base_url: ElevenLabs API base URL
        default_voice_id: Default voice ID for generation
        cache_dir: Directory for cached audio files
        cache_ttl: Time-to-live for cached files (seconds)
    """

    # ElevenLabs API configuration
    BASE_URL = "https://api.elevenlabs.io/v1"

    # Popular Indian English voices (these are example IDs - replace with actual)
    INDIAN_VOICES = {
        "indian_female_1": "21m00Tcm4TlvDq8ikWAM",  # Default female
        "indian_male_1": "pNInz6obpgDQGcFmaJgB",    # Default male
    }

    # Audio format configurations
    AUDIO_FORMATS = {
        "mp3_44100_128": {
            "format": "mp3_44100_128",
            "extension": "mp3",
            "mime_type": "audio/mpeg"
        },
        "mp3_22050_32": {
            "format": "mp3_22050_32",
            "extension": "mp3",
            "mime_type": "audio/mpeg"
        },
        "pcm_16000": {
            "format": "pcm_16000",
            "extension": "wav",
            "mime_type": "audio/wav"
        }
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        default_voice_id: Optional[str] = None,
        cache_dir: Optional[str] = None,
        cache_ttl: int = 86400,  # 24 hours
        audio_format: str = "mp3_44100_128"
    ):
        """
        Initialize the TTS service.

        Args:
            api_key: ElevenLabs API key (defaults to ELEVEN_API_KEY env var)
            default_voice_id: Default voice ID (defaults to Indian English female)
            cache_dir: Directory for audio cache (defaults to ./data/cache/tts)
            cache_ttl: Cache time-to-live in seconds (default: 24 hours)
            audio_format: Audio format key from AUDIO_FORMATS
        """
        # Get API key from parameter or environment
        self.api_key = api_key or os.getenv("ELEVEN_API_KEY")
        self.has_api_key = bool(self.api_key)

        if not self.has_api_key:
            logger.warning(
                "No ElevenLabs API key found. Service will use fallback TTS only. "
                "Set ELEVEN_API_KEY environment variable to enable ElevenLabs."
            )

        # Set default voice
        self.default_voice_id = default_voice_id or self.INDIAN_VOICES["indian_female_1"]

        # Audio format configuration
        if audio_format not in self.AUDIO_FORMATS:
            raise ValueError(f"Invalid audio format: {audio_format}")
        self.audio_format_config = self.AUDIO_FORMATS[audio_format]

        # Cache configuration
        if cache_dir:
            self.cache_dir = Path(cache_dir)
        else:
            self.cache_dir = Path("./data/cache/tts")

        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_ttl = cache_ttl

        # API URLs
        self.tts_url = f"{self.BASE_URL}/text-to-speech"
        self.voices_url = f"{self.BASE_URL}/voices"

        logger.info(
            f"Initialized TTS service: "
            f"api_enabled={self.has_api_key}, "
            f"voice={self.default_voice_id}, "
            f"cache_dir={self.cache_dir}"
        )

    def _get_cache_key(self, text: str, voice_id: str) -> str:
        """
        Generate cache key for text and voice combination.

        Args:
            text: Text to synthesize
            voice_id: Voice ID

        Returns:
            Cache key (hash)
        """
        key_string = f"{text}:{voice_id}:{self.audio_format_config['format']}"
        return hashlib.md5(key_string.encode()).hexdigest()

    def _get_cache_path(self, cache_key: str) -> Path:
        """Get file path for cached audio."""
        extension = self.audio_format_config["extension"]
        return self.cache_dir / f"{cache_key}.{extension}"

    def _is_cache_valid(self, cache_path: Path) -> bool:
        """
        Check if cached file exists and is not expired.

        Args:
            cache_path: Path to cached file

        Returns:
            True if cache is valid, False otherwise
        """
        if not cache_path.exists():
            return False

        # Check if file is too old
        file_age = datetime.now().timestamp() - cache_path.stat().st_mtime
        if file_age > self.cache_ttl:
            logger.debug(f"Cache expired: {cache_path}")
            return False

        return True

    async def _load_from_cache(self, cache_key: str) -> Optional[bytes]:
        """
        Load audio from cache if available.

        Args:
            cache_key: Cache key

        Returns:
            Audio bytes if found and valid, None otherwise
        """
        cache_path = self._get_cache_path(cache_key)

        if self._is_cache_valid(cache_path):
            try:
                async with aiofiles.open(cache_path, "rb") as f:
                    audio_bytes = await f.read()
                logger.debug(f"Loaded audio from cache: {cache_key}")
                return audio_bytes
            except Exception as e:
                logger.warning(f"Failed to load from cache: {e}")
                return None

        return None

    async def _save_to_cache(self, cache_key: str, audio_bytes: bytes) -> None:
        """
        Save audio to cache.

        Args:
            cache_key: Cache key
            audio_bytes: Audio data to cache
        """
        try:
            cache_path = self._get_cache_path(cache_key)
            async with aiofiles.open(cache_path, "wb") as f:
                await f.write(audio_bytes)
            logger.debug(f"Saved audio to cache: {cache_key}")
        except Exception as e:
            logger.warning(f"Failed to save to cache: {e}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(TTSAPIError)
    )
    async def generate_speech(
        self,
        text: str,
        voice_id: Optional[str] = None,
        use_cache: bool = True
    ) -> bytes:
        """
        Generate speech from text using ElevenLabs API.

        Args:
            text: Text to synthesize
            voice_id: Voice ID (uses default if not specified)
            use_cache: Whether to use cached audio if available

        Returns:
            Audio bytes in configured format

        Raises:
            TTSAPIError: If API call fails
            TTSError: For other TTS-related errors
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        # Use default voice if not specified
        voice_id = voice_id or self.default_voice_id

        # Check cache first
        if use_cache:
            cache_key = self._get_cache_key(text, voice_id)
            cached_audio = await self._load_from_cache(cache_key)
            if cached_audio:
                return cached_audio

        # Check if API is available
        if not self.has_api_key:
            raise TTSError(
                "ElevenLabs API key not configured. "
                "Please set ELEVEN_API_KEY environment variable."
            )

        # Prepare API request
        url = f"{self.tts_url}/{voice_id}"

        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }

        payload = {
            "text": text,
            "model_id": "eleven_multilingual_v2",  # Supports Indian English
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
                "style": 0.0,
                "use_speaker_boost": True
            }
        }

        logger.info(f"TTS: Generating speech for text (length={len(text)}) with voice={voice_id}")
        logger.debug(f"TTS: API URL: {url}")
        logger.debug(f"TTS: Text preview: {text[:100]}...")

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json=payload,
                    headers=headers
                ) as response:
                    logger.debug(f"TTS: API response status: {response.status}")

                    if response.status == 200:
                        audio_bytes = await response.read()

                        # Save to cache
                        if use_cache:
                            await self._save_to_cache(cache_key, audio_bytes)

                        logger.info(f"✓ TTS: Generated speech successfully: {len(audio_bytes)} bytes")
                        return audio_bytes

                    elif response.status == 401:
                        error_text = await response.text()
                        raise TTSAPIError(f"Authentication failed: {error_text}")

                    elif response.status == 429:
                        error_text = await response.text()
                        raise TTSAPIError(f"Rate limit exceeded: {error_text}")

                    else:
                        error_text = await response.text()
                        raise TTSAPIError(
                            f"API error ({response.status}): {error_text}"
                        )

        except aiohttp.ClientError as e:
            error_msg = f"HTTP client error: {str(e)}"
            logger.error(error_msg)
            raise TTSAPIError(error_msg)

        except TTSAPIError:
            raise

        except Exception as e:
            error_msg = f"Unexpected error during speech generation: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise TTSError(error_msg)

    async def save_audio(
        self,
        audio_bytes: bytes,
        filepath: str
    ) -> str:
        """
        Save audio bytes to file.

        Args:
            audio_bytes: Audio data
            filepath: Destination file path

        Returns:
            Absolute path to saved file
        """
        try:
            file_path = Path(filepath)
            file_path.parent.mkdir(parents=True, exist_ok=True)

            async with aiofiles.open(file_path, "wb") as f:
                await f.write(audio_bytes)

            logger.info(f"Saved audio to: {file_path}")
            return str(file_path.absolute())

        except Exception as e:
            error_msg = f"Failed to save audio: {str(e)}"
            logger.error(error_msg)
            raise TTSError(error_msg)

    async def get_available_voices(self) -> List[Dict[str, Any]]:
        """
        Get list of available voices from ElevenLabs API.

        Returns:
            List of voice dictionaries with id, name, and other metadata

        Raises:
            TTSAPIError: If API call fails
        """
        if not self.has_api_key:
            logger.warning("API key not configured, returning default voices")
            return [
                {
                    "voice_id": vid,
                    "name": name,
                    "category": "Indian English"
                }
                for name, vid in self.INDIAN_VOICES.items()
            ]

        headers = {
            "xi-api-key": self.api_key
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.voices_url,
                    headers=headers
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        voices = data.get("voices", [])
                        logger.info(f"Retrieved {len(voices)} voices")
                        return voices
                    else:
                        error_text = await response.text()
                        raise TTSAPIError(
                            f"Failed to get voices ({response.status}): {error_text}"
                        )

        except Exception as e:
            logger.error(f"Error getting voices: {e}")
            raise TTSAPIError(f"Failed to retrieve voices: {str(e)}")

    async def speak_question(
        self,
        text: str,
        voice_id: Optional[str] = None
    ) -> bytes:
        """
        Convenience method to generate speech for interview questions.

        This is a wrapper around generate_speech with appropriate settings
        for question reading.

        Args:
            text: Question text
            voice_id: Voice ID (uses default if not specified)

        Returns:
            Audio bytes
        """
        return await self.generate_speech(text, voice_id=voice_id)

    def clear_cache(self, older_than_days: Optional[int] = None) -> int:
        """
        Clear cached audio files.

        Args:
            older_than_days: Only delete files older than this many days.
                           If None, deletes all cache files.

        Returns:
            Number of files deleted
        """
        deleted_count = 0

        try:
            for cache_file in self.cache_dir.glob("*"):
                if not cache_file.is_file():
                    continue

                # Check age if specified
                if older_than_days is not None:
                    file_age_days = (
                        datetime.now().timestamp() - cache_file.stat().st_mtime
                    ) / 86400

                    if file_age_days < older_than_days:
                        continue

                # Delete file
                cache_file.unlink()
                deleted_count += 1

            logger.info(f"Cleared {deleted_count} cached audio files")
            return deleted_count

        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return deleted_count

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the audio cache.

        Returns:
            Dictionary with cache statistics
        """
        try:
            cache_files = list(self.cache_dir.glob("*"))
            total_size = sum(f.stat().st_size for f in cache_files if f.is_file())

            return {
                "cache_dir": str(self.cache_dir),
                "file_count": len(cache_files),
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "cache_ttl_hours": self.cache_ttl / 3600
            }

        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}

    async def generate_question_audio_batch(
        self,
        questions: List[str],
        session_id: str,
        voice_id: Optional[str] = None,
        output_dir: Optional[str] = None
    ) -> List[str]:
        """
        Generate audio for multiple questions and save to session directory.

        This method generates TTS audio for all interview questions at once,
        with proper caching and fallback handling.

        Args:
            questions: List of question texts
            session_id: Interview session ID
            voice_id: Voice ID (uses default if not specified)
            output_dir: Output directory (defaults to data/audio/questions/{session_id})

        Returns:
            List of file paths to generated audio files

        Raises:
            TTSError: If generation fails for all questions
        """
        if not questions:
            raise ValueError("Questions list cannot be empty")

        # Set output directory
        if output_dir:
            output_path = Path(output_dir)
        else:
            output_path = Path(f"./data/audio/questions/{session_id}")

        output_path.mkdir(parents=True, exist_ok=True)

        logger.info(f"Generating audio for {len(questions)} questions in session {session_id}")

        audio_files = []
        successful = 0
        failed = 0

        for idx, question_text in enumerate(questions, 1):
            try:
                # Generate audio
                audio_bytes = await self.generate_speech(
                    text=question_text,
                    voice_id=voice_id,
                    use_cache=True  # Always use cache for questions
                )

                # Save to file
                extension = self.audio_format_config["extension"]
                filename = f"question_{idx}.{extension}"
                filepath = output_path / filename

                saved_path = await self.save_audio(audio_bytes, str(filepath))
                audio_files.append(saved_path)
                successful += 1

                logger.info(f"✓ Generated question {idx}/{len(questions)}: {filepath}")

            except Exception as e:
                logger.error(f"✗ Failed to generate question {idx}: {e}")
                # Add None placeholder for failed generation
                audio_files.append(None)
                failed += 1

        logger.info(
            f"Question audio generation complete: {successful} succeeded, {failed} failed"
        )

        if failed == len(questions):
            raise TTSError("Failed to generate audio for all questions")

        return audio_files

    async def generate_speech_with_fallback(
        self,
        text: str,
        voice_id: Optional[str] = None,
        use_cache: bool = True
    ) -> Optional[bytes]:
        """
        Generate speech with graceful fallback handling.

        Attempts to generate speech via ElevenLabs API. If that fails,
        returns None to trigger browser-based TTS fallback.

        Args:
            text: Text to synthesize
            voice_id: Voice ID (uses default if not specified)
            use_cache: Whether to use cached audio

        Returns:
            Audio bytes if successful, None if fallback needed
        """
        try:
            return await self.generate_speech(text, voice_id, use_cache)
        except TTSError as e:
            logger.warning(f"TTS generation failed, triggering fallback: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected TTS error, triggering fallback: {e}")
            return None

    async def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on TTS service.

        Returns:
            Dictionary with health status
        """
        health = {
            "status": "unknown",
            "api_configured": self.has_api_key,
            "cache_dir_exists": self.cache_dir.exists(),
            "cache_writable": False,
            "api_accessible": False,
        }

        # Check cache directory is writable
        try:
            test_file = self.cache_dir / ".health_check"
            test_file.write_text("test")
            test_file.unlink()
            health["cache_writable"] = True
        except Exception as e:
            logger.warning(f"Cache directory not writable: {e}")

        # Check API accessibility
        if self.has_api_key:
            try:
                # Try to get voices (lightweight API call)
                voices = await self.get_available_voices()
                if voices:
                    health["api_accessible"] = True
                    health["available_voices"] = len(voices)
            except Exception as e:
                logger.warning(f"API not accessible: {e}")

        # Determine overall status
        if health["api_configured"] and health["api_accessible"]:
            health["status"] = "healthy"
        elif health["cache_writable"]:
            health["status"] = "degraded"  # Can use cache but not API
        else:
            health["status"] = "unhealthy"

        return health

    def __repr__(self) -> str:
        """String representation of TTS service."""
        return (
            f"TTSService("
            f"api_enabled={self.has_api_key}, "
            f"voice={self.default_voice_id}, "
            f"format={self.audio_format_config['format']}"
            f")"
        )
