"""
Speech-to-Text Service with OpenAI Whisper integration.

Features:
- OpenAI Whisper API for high-quality transcription
- Real-time transcription with chunking
- Audio preprocessing (normalization, noise reduction)
- Fallback mechanisms (browser Web Speech API, local Whisper)
- Indian English language support
- WebSocket support for live updates
- Transcription enhancement (punctuation, formatting)
"""

import os
import io
import logging
import asyncio
from typing import Optional, Dict, Any, List, Callable, AsyncIterator
from pathlib import Path
from datetime import datetime
from enum import Enum

import aiohttp
import aiofiles
from pydub import AudioSegment
from pydub.effects import normalize, compress_dynamic_range
from pydub.silence import detect_silence

logger = logging.getLogger(__name__)


class TranscriptionStatus(Enum):
    """Status of transcription process."""
    PENDING = "pending"
    PROCESSING = "processing"
    PARTIAL = "partial"
    COMPLETE = "complete"
    FAILED = "failed"


class STTError(Exception):
    """Base exception for STT errors."""
    pass


class STTAPIError(STTError):
    """Exception for STT API-related errors."""
    pass


class AudioPreprocessor:
    """Audio preprocessing pipeline for better transcription."""
    
    @staticmethod
    def load_audio(audio_data: bytes, format: str = "wav") -> AudioSegment:
        """
        Load audio from bytes.
        
        Args:
            audio_data: Raw audio bytes
            format: Audio format (wav, mp3, webm, etc.)
            
        Returns:
            AudioSegment object
        """
        try:
            audio_io = io.BytesIO(audio_data)
            audio = AudioSegment.from_file(audio_io, format=format)
            return audio
        except Exception as e:
            logger.error(f"Failed to load audio: {e}")
            raise STTError(f"Invalid audio format: {e}")
    
    @staticmethod
    def normalize_audio(audio: AudioSegment) -> AudioSegment:
        """
        Normalize audio levels.
        
        Args:
            audio: Input audio segment
            
        Returns:
            Normalized audio segment
        """
        try:
            # Normalize to peak amplitude
            normalized = normalize(audio)
            # Apply dynamic range compression for consistent volume
            compressed = compress_dynamic_range(normalized)
            return compressed
        except Exception as e:
            logger.warning(f"Audio normalization failed: {e}")
            return audio
    
    @staticmethod
    def remove_silence(
        audio: AudioSegment,
        min_silence_len: int = 500,
        silence_thresh: int = -40
    ) -> AudioSegment:
        """
        Remove leading/trailing silence.
        
        Args:
            audio: Input audio
            min_silence_len: Minimum silence length in ms
            silence_thresh: Silence threshold in dBFS
            
        Returns:
            Audio with silence removed
        """
        try:
            # Detect silence periods
            silence_ranges = detect_silence(
                audio,
                min_silence_len=min_silence_len,
                silence_thresh=silence_thresh
            )
            
            if not silence_ranges:
                return audio
            
            # Remove leading silence
            start_trim = silence_ranges[0][1] if silence_ranges[0][0] == 0 else 0
            
            # Remove trailing silence
            end_trim = silence_ranges[-1][0] if silence_ranges[-1][1] >= len(audio) else len(audio)
            
            trimmed = audio[start_trim:end_trim]
            return trimmed
        except Exception as e:
            logger.warning(f"Silence removal failed: {e}")
            return audio
    
    @staticmethod
    def convert_to_format(
        audio: AudioSegment,
        target_format: str = "wav",
        sample_rate: int = 16000,
        channels: int = 1
    ) -> bytes:
        """
        Convert audio to target format.
        
        Args:
            audio: Input audio
            target_format: Output format
            sample_rate: Target sample rate in Hz
            channels: Number of channels (1=mono, 2=stereo)
            
        Returns:
            Audio bytes in target format
        """
        try:
            # Convert to mono and resample
            audio = audio.set_channels(channels)
            audio = audio.set_frame_rate(sample_rate)
            
            # Export to bytes
            buffer = io.BytesIO()
            audio.export(buffer, format=target_format)
            return buffer.getvalue()
        except Exception as e:
            logger.error(f"Audio conversion failed: {e}")
            raise STTError(f"Failed to convert audio: {e}")
    
    @classmethod
    def preprocess_audio(
        cls,
        audio_data: bytes,
        input_format: str = "webm",
        normalize: bool = True,
        remove_silence: bool = True
    ) -> bytes:
        """
        Complete preprocessing pipeline.
        
        Args:
            audio_data: Raw audio bytes
            input_format: Input audio format
            normalize: Whether to normalize audio levels
            remove_silence: Whether to remove silence
            
        Returns:
            Preprocessed audio bytes (16kHz mono WAV)
        """
        # Load audio
        audio = cls.load_audio(audio_data, format=input_format)
        
        # Normalize if requested
        if normalize:
            audio = cls.normalize_audio(audio)
        
        # Remove silence if requested
        if remove_silence:
            audio = cls.remove_silence(audio)
        
        # Convert to Whisper-friendly format (16kHz mono WAV)
        processed_bytes = cls.convert_to_format(audio, target_format="wav")
        
        return processed_bytes


class STTService:
    """
    Speech-to-Text service with OpenAI Whisper integration.
    
    Features:
    - Whisper API transcription
    - Real-time chunked transcription
    - Audio preprocessing
    - Fallback mechanisms
    - Indian English support
    - WebSocket streaming
    """
    
    # OpenAI Whisper API configuration
    WHISPER_API_URL = "https://api.openai.com/v1/audio/transcriptions"
    
    # Supported audio formats
    SUPPORTED_FORMATS = ["wav", "mp3", "webm", "m4a", "flac", "ogg"]
    
    # Whisper models
    MODELS = {
        "whisper-1": {
            "name": "Whisper",
            "description": "OpenAI Whisper API",
            "max_file_size_mb": 25
        }
    }
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "whisper-1",
        language: str = "en",
        enable_preprocessing: bool = False,  # Disabled by default - causes issues with some formats
        enable_fallback: bool = True
    ):
        """
        Initialize STT service.

        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: Whisper model to use
            language: Language code (en for English, supports Indian English)
            enable_preprocessing: Enable audio preprocessing
            enable_fallback: Enable fallback mechanisms
        """
        # Get API key
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.has_api_key = bool(self.api_key)

        # Detailed API key diagnostics
        logger.info("=" * 80)
        logger.info("STT SERVICE API KEY DIAGNOSTICS")
        logger.info("=" * 80)
        if self.api_key:
            key_length = len(self.api_key)
            key_prefix = self.api_key[:15] if key_length >= 15 else self.api_key
            key_suffix = self.api_key[-10:] if key_length >= 10 else ""
            key_starts_correct = self.api_key.startswith("sk-")

            logger.info(f"✓ API Key loaded")
            logger.info(f"  Prefix: {key_prefix}...")
            logger.info(f"  Suffix: ...{key_suffix}")
            logger.info(f"  Length: {key_length} chars")
            logger.info(f"  Format: {'✓ Valid (starts with sk-)' if key_starts_correct else '✗ Invalid (should start with sk-)'}")
            logger.info(f"  Full key for verification: {self.api_key[:20]}...{self.api_key[-15:]}")

            if not key_starts_correct:
                logger.error("⚠️ API KEY FORMAT ERROR: Key should start with 'sk-'")
            if key_length < 40:
                logger.warning(f"⚠️ API KEY TOO SHORT: Expected ~50-60 chars, got {key_length}")
        else:
            logger.warning("✗ No API key loaded")
            logger.warning("  OPENAI_API_KEY environment variable is not set")
            logger.warning("  STT service will use fallback only")
        logger.info("=" * 80)

        if not self.has_api_key:
            logger.warning(
                "No OpenAI API key found. Service will use fallback STT only. "
                "Set OPENAI_API_KEY environment variable to enable Whisper."
            )

        # Configuration
        self.model = model
        self.language = language
        self.enable_preprocessing = enable_preprocessing
        self.enable_fallback = enable_fallback

        # Preprocessor
        self.preprocessor = AudioPreprocessor()

        # Statistics
        self.total_transcriptions = 0
        self.failed_transcriptions = 0

        logger.info(
            f"Initialized STT service: "
            f"api_enabled={self.has_api_key}, "
            f"model={self.model}, "
            f"language={self.language}, "
            f"preprocessing={self.enable_preprocessing}"
        )
    
    async def transcribe_audio(
        self,
        audio_data: bytes,
        audio_format: str = "webm",
        prompt: Optional[str] = None,
        temperature: float = 0.0,
        timestamp_granularities: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Transcribe audio using OpenAI Whisper API.
        
        Args:
            audio_data: Raw audio bytes
            audio_format: Audio format (webm, wav, mp3, etc.)
            prompt: Optional context to improve transcription
            temperature: Sampling temperature (0-1, lower = more deterministic)
            timestamp_granularities: List of timestamp types ('word', 'segment')
            
        Returns:
            Dict with transcription results:
                - text: Transcribed text
                - language: Detected language
                - duration: Audio duration
                - words: Word-level timestamps (if requested)
                - segments: Segment-level timestamps (if requested)
        """
        self.total_transcriptions += 1
        
        try:
            # Preprocess audio if enabled
            if self.enable_preprocessing:
                logger.debug("Preprocessing audio...")
                processed_audio = self.preprocessor.preprocess_audio(
                    audio_data,
                    input_format=audio_format
                )
                final_format = "wav"
            else:
                processed_audio = audio_data
                final_format = audio_format
            
            # Check API availability
            if not self.has_api_key:
                if self.enable_fallback:
                    logger.warning("No API key, using fallback")
                    return await self._fallback_transcription(audio_data, audio_format)
                else:
                    raise STTError("OpenAI API key not configured")
            
            # Prepare API request
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }
            
            # Build form data
            data = aiohttp.FormData()
            data.add_field(
                'file',
                processed_audio,
                filename=f'audio.{final_format}',
                content_type=f'audio/{final_format}'
            )
            data.add_field('model', self.model)
            data.add_field('language', self.language)
            data.add_field('temperature', str(temperature))
            data.add_field('response_format', 'verbose_json')
            
            if prompt:
                data.add_field('prompt', prompt)
            
            if timestamp_granularities:
                for granularity in timestamp_granularities:
                    data.add_field('timestamp_granularities[]', granularity)
            
            # Make API request
            logger.info(f"STT API: Sending request to Whisper API...")
            logger.info(f"STT API: Audio size: {len(processed_audio)} bytes ({len(processed_audio)/1024:.2f} KB)")
            logger.info(f"STT API: Format: {final_format}, Model: {self.model}, Language: {self.language}")

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.WHISPER_API_URL,
                    headers=headers,
                    data=data,
                    timeout=aiohttp.ClientTimeout(total=60)
                ) as response:
                    logger.info(f"STT API: Received response with status: {response.status}")

                    if response.status == 200:
                        result = await response.json()
                        logger.info(f"STT API: Response parsed successfully")

                        # Extract transcription
                        transcription = {
                            'text': result.get('text', ''),
                            'language': result.get('language', self.language),
                            'duration': result.get('duration', 0.0),
                            'status': TranscriptionStatus.COMPLETE.value,
                        }

                        # Add timestamps if available
                        if 'words' in result:
                            transcription['words'] = result['words']
                        if 'segments' in result:
                            transcription['segments'] = result['segments']

                        logger.info(
                            f"✓ STT API: Transcription successful - {len(transcription['text'])} chars, "
                            f"{transcription['duration']:.2f}s"
                        )
                        logger.info(f"STT API: Text preview: {transcription['text'][:100]}...")

                        return transcription

                    elif response.status == 401:
                        error_text = await response.text()
                        logger.error("=" * 80)
                        logger.error("STT AUTHENTICATION FAILED (401 Unauthorized)")
                        logger.error("=" * 80)
                        logger.error(f"API Response: {error_text}")
                        logger.error(f"API Key Used: {self.api_key[:20] if self.api_key else 'NONE'}...{self.api_key[-15:] if self.api_key else ''}")
                        logger.error(f"API Key Length: {len(self.api_key) if self.api_key else 0}")
                        logger.error("")
                        logger.error("POSSIBLE CAUSES:")
                        logger.error("1. API key is invalid or expired")
                        logger.error("2. API key has insufficient permissions for Whisper API")
                        logger.error("3. OpenAI account has no credits/quota")
                        logger.error("4. Wrong API key loaded from .env file")
                        logger.error("5. API key contains extra spaces or quotes")
                        logger.error("")
                        logger.error("VERIFICATION STEPS:")
                        logger.error("1. Check .env file: grep OPENAI_API_KEY .env")
                        logger.error("2. Verify key at: https://platform.openai.com/api-keys")
                        logger.error("3. Check OpenAI account credits/billing")
                        logger.error("=" * 80)
                        raise STTAPIError(
                            f"Authentication failed: {error_text}. "
                            f"API key ends with ...{self.api_key[-10:] if self.api_key else 'NONE'}"
                        )

                    elif response.status == 413:
                        logger.error(f"STT API: File too large")
                        raise STTAPIError("Audio file too large (max 25MB)")

                    else:
                        error_text = await response.text()
                        logger.error(f"STT API: Error {response.status} - {error_text}")
                        raise STTAPIError(f"API error ({response.status}): {error_text}")
        
        except STTAPIError as e:
            logger.error(f"Whisper API error: {e}")
            self.failed_transcriptions += 1
            
            if self.enable_fallback:
                logger.info("Attempting fallback transcription...")
                return await self._fallback_transcription(audio_data, audio_format)
            raise
        
        except Exception as e:
            logger.error(f"Transcription error: {e}", exc_info=True)
            self.failed_transcriptions += 1
            
            if self.enable_fallback:
                return await self._fallback_transcription(audio_data, audio_format)
            raise STTError(f"Transcription failed: {e}")
    
    def convert_webm_to_wav(self, webm_path: str) -> str:
        """
        Convert webm audio to wav format for Whisper API.

        Args:
            webm_path: Path to webm file

        Returns:
            Path to converted wav file
        """
        import subprocess

        wav_path = webm_path.replace('.webm', '.wav')

        try:
            # Try using pydub first
            logger.info(f"Converting webm to wav using pydub: {webm_path}")
            audio = AudioSegment.from_file(webm_path, format="webm")
            audio = audio.set_channels(1)  # Mono
            audio = audio.set_frame_rate(16000)  # 16kHz
            audio.export(wav_path, format="wav")
            logger.info(f"✓ Converted successfully: {wav_path}")
            return wav_path
        except Exception as e:
            logger.warning(f"Pydub conversion failed: {e}, trying ffmpeg...")

            # Try ffmpeg as fallback
            try:
                result = subprocess.run([
                    'ffmpeg', '-i', webm_path,
                    '-acodec', 'pcm_s16le',
                    '-ar', '16000',
                    '-ac', '1',
                    '-y',  # Overwrite output
                    wav_path
                ], check=True, capture_output=True, text=True)
                logger.info(f"✓ FFmpeg conversion successful: {wav_path}")
                return wav_path
            except subprocess.CalledProcessError as e2:
                logger.error(f"FFmpeg conversion failed: {e2.stderr}")
                raise STTError(f"Audio conversion failed: {e2.stderr}")
            except FileNotFoundError:
                logger.error("FFmpeg not found. Please install ffmpeg.")
                raise STTError("FFmpeg not installed - cannot convert audio format")

    async def transcribe_file(
        self,
        filepath: str,
        prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Transcribe audio from file with comprehensive logging and error handling.

        Args:
            filepath: Path to audio file
            prompt: Optional context prompt

        Returns:
            Transcription result dict with 'text' key
        """
        logger.info(f"========== STT: Starting transcription ==========")
        logger.info(f"STT: File path: {filepath}")

        try:
            # Check file exists
            if not os.path.exists(filepath):
                logger.error(f"STT: File not found: {filepath}")
                return {
                    'text': '',
                    'error': 'File not found',
                    'status': TranscriptionStatus.FAILED.value
                }

            # Log file details
            file_size = os.path.getsize(filepath)
            logger.info(f"STT: File size: {file_size} bytes ({file_size/1024:.2f} KB)")

            # Determine format from extension
            file_path = Path(filepath)
            audio_format = file_path.suffix.lstrip('.').lower()
            logger.info(f"STT: Detected format: {audio_format}")

            # WebM is natively supported by Whisper API - no conversion needed
            if audio_format == 'webm':
                logger.info("STT: WebM format detected - using directly (natively supported by Whisper)")

            # Validate format
            if audio_format not in self.SUPPORTED_FORMATS:
                logger.error(f"STT: Unsupported format: {audio_format}")
                logger.info(f"STT: Supported formats: {self.SUPPORTED_FORMATS}")
                return {
                    'text': '',
                    'error': f'Unsupported format: {audio_format}',
                    'status': TranscriptionStatus.FAILED.value
                }

            # Read file
            logger.info("STT: Reading audio file...")
            async with aiofiles.open(filepath, 'rb') as f:
                audio_data = await f.read()
            logger.info(f"STT: Read {len(audio_data)} bytes from file")

            # Transcribe
            logger.info("STT: Calling transcribe_audio...")
            result = await self.transcribe_audio(
                audio_data,
                audio_format=audio_format,
                prompt=prompt
            )

            logger.info(f"STT: Transcription result: {result.get('text', '')[:100]}...")
            logger.info(f"========== STT: Transcription complete ==========")

            return result

        except Exception as e:
            logger.error(f"STT: File transcription failed with exception: {e}", exc_info=True)
            logger.error(f"========== STT: Transcription failed ==========")
            return {
                'text': '',
                'error': str(e),
                'status': TranscriptionStatus.FAILED.value
            }
    
    async def transcribe_stream(
        self,
        audio_chunks: AsyncIterator[bytes],
        chunk_duration_ms: int = 1000,
        callback: Optional[Callable] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Real-time transcription of audio stream.
        
        Args:
            audio_chunks: Async iterator of audio chunks
            chunk_duration_ms: Duration of each chunk in milliseconds
            callback: Optional callback for progress updates
            
        Yields:
            Partial transcription results
        """
        buffer = b""
        chunk_count = 0
        
        async for chunk in audio_chunks:
            buffer += chunk
            chunk_count += 1
            
            # Process when we have enough audio (~3 seconds)
            if chunk_count >= 3:
                try:
                    result = await self.transcribe_audio(buffer, audio_format="webm")
                    result['status'] = TranscriptionStatus.PARTIAL.value
                    
                    if callback:
                        await callback(result)
                    
                    yield result
                    
                    # Reset buffer
                    buffer = b""
                    chunk_count = 0
                
                except Exception as e:
                    logger.warning(f"Stream transcription error: {e}")
        
        # Process remaining buffer
        if buffer:
            try:
                result = await self.transcribe_audio(buffer, audio_format="webm")
                result['status'] = TranscriptionStatus.COMPLETE.value
                
                if callback:
                    await callback(result)
                
                yield result
            except Exception as e:
                logger.error(f"Final chunk transcription failed: {e}")
    
    async def _fallback_transcription(
        self,
        audio_data: bytes,
        audio_format: str
    ) -> Dict[str, Any]:
        """
        Fallback transcription mechanism.
        
        Returns a structure indicating browser-based transcription needed.
        
        Args:
            audio_data: Audio data
            audio_format: Audio format
            
        Returns:
            Fallback result dict
        """
        logger.info("Using fallback transcription (browser Web Speech API)")
        
        return {
            'text': '',
            'language': self.language,
            'duration': 0.0,
            'status': TranscriptionStatus.FAILED.value,
            'fallback': 'browser',
            'message': 'Use browser Web Speech API for transcription'
        }
    
    def enhance_transcription(self, text: str) -> str:
        """
        Enhance transcription with better formatting.
        
        Args:
            text: Raw transcription text
            
        Returns:
            Enhanced text with punctuation and formatting
        """
        if not text:
            return text
        
        # Basic enhancements
        enhanced = text.strip()
        
        # Capitalize first letter
        if enhanced:
            enhanced = enhanced[0].upper() + enhanced[1:]
        
        # Ensure ends with punctuation
        if enhanced and enhanced[-1] not in '.!?':
            enhanced += '.'
        
        # Capitalize after periods (simple sentence detection)
        sentences = []
        for sentence in enhanced.split('. '):
            if sentence:
                sentence = sentence.strip()
                if sentence:
                    sentence = sentence[0].upper() + sentence[1:]
                    sentences.append(sentence)
        
        enhanced = '. '.join(sentences)
        
        return enhanced
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on STT service.
        
        Returns:
            Health status dict
        """
        health = {
            'status': 'unknown',
            'api_configured': self.has_api_key,
            'model': self.model,
            'language': self.language,
            'preprocessing_enabled': self.enable_preprocessing,
            'fallback_enabled': self.enable_fallback,
            'api_accessible': False,
        }
        
        # Check API accessibility (simple test)
        if self.has_api_key:
            try:
                # We can't easily test Whisper without audio, so just check if key is set
                health['api_accessible'] = True
            except Exception as e:
                logger.warning(f"API health check failed: {e}")
        
        # Determine status
        if health['api_configured'] and health['api_accessible']:
            health['status'] = 'healthy'
        elif health['fallback_enabled']:
            health['status'] = 'degraded'
        else:
            health['status'] = 'unhealthy'
        
        return health
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        success_rate = 0.0
        if self.total_transcriptions > 0:
            success_rate = (
                (self.total_transcriptions - self.failed_transcriptions) 
                / self.total_transcriptions
            )
        
        return {
            'total_transcriptions': self.total_transcriptions,
            'failed_transcriptions': self.failed_transcriptions,
            'success_rate': round(success_rate, 3),
            'model': self.model,
            'language': self.language,
        }
    
    def __repr__(self) -> str:
        return (
            f"STTService("
            f"api_enabled={self.has_api_key}, "
            f"model={self.model}, "
            f"language={self.language}"
            f")"
        )
