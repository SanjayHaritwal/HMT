"""
Audio services package.

This package provides audio-related services including:
- Text-to-Speech (TTS) with ElevenLabs integration
- Speech-to-Text (STT) for transcription
- Audio file management and processing
"""

from backend.services.audio.tts_service import TTSService

__all__ = ["TTSService"]
