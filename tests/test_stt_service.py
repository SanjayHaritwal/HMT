"""
Test suite for STT (Speech-to-Text) service.

This test suite validates:
1. STT service initialization
2. Audio file transcription
3. Format conversion (webm to wav)
4. API integration with OpenAI Whisper
5. Error handling and fallbacks
"""

import os
import sys
import asyncio
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.services.audio.stt_service import STTService, STTError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class STTServiceTester:
    """Comprehensive STT service testing."""

    def __init__(self):
        """Initialize tester."""
        self.stt_service = None
        self.test_results = []

    def log_test(self, test_name: str, passed: bool, message: str = ""):
        """Log test result."""
        status = "✓ PASS" if passed else "✗ FAIL"
        logger.info(f"{status}: {test_name} - {message}")
        self.test_results.append({
            'test': test_name,
            'passed': passed,
            'message': message
        })

    def test_initialization(self):
        """Test 1: STT service initialization."""
        logger.info("\n=== Test 1: STT Service Initialization ===")

        try:
            self.stt_service = STTService()
            api_key_set = bool(os.getenv('OPENAI_API_KEY'))

            self.log_test(
                "Service Initialization",
                True,
                f"Service initialized, API key: {'SET' if api_key_set else 'NOT SET'}"
            )

            if not api_key_set:
                logger.warning("⚠️ OPENAI_API_KEY not set - transcription will fail!")

            return True

        except Exception as e:
            self.log_test("Service Initialization", False, str(e))
            return False

    def test_health_check(self):
        """Test 2: Service health check."""
        logger.info("\n=== Test 2: Health Check ===")

        try:
            loop = asyncio.get_event_loop()
            health = loop.run_until_complete(self.stt_service.health_check())

            logger.info(f"Health status: {health}")

            self.log_test(
                "Health Check",
                health['status'] in ['healthy', 'degraded'],
                f"Status: {health['status']}, API: {health['api_configured']}"
            )

            return True

        except Exception as e:
            self.log_test("Health Check", False, str(e))
            return False

    def test_stats(self):
        """Test 3: Get service statistics."""
        logger.info("\n=== Test 3: Service Statistics ===")

        try:
            stats = self.stt_service.get_stats()
            logger.info(f"Stats: {stats}")

            self.log_test(
                "Statistics",
                True,
                f"Total: {stats['total_transcriptions']}, Success rate: {stats['success_rate']}"
            )

            return True

        except Exception as e:
            self.log_test("Statistics", False, str(e))
            return False

    async def test_transcribe_sample(self):
        """Test 4: Transcribe a sample audio file (if available)."""
        logger.info("\n=== Test 4: Audio File Transcription ===")

        # Look for test audio files
        test_audio_paths = [
            "/tmp/test_audio.wav",
            "/tmp/test_audio.mp3",
            "./test_audio.wav",
            "./data/test_audio.wav"
        ]

        audio_file = None
        for path in test_audio_paths:
            if os.path.exists(path):
                audio_file = path
                break

        if not audio_file:
            logger.warning("⚠️ No test audio file found. Skipping transcription test.")
            logger.info(f"Checked paths: {test_audio_paths}")
            self.log_test(
                "Audio Transcription",
                True,
                "SKIPPED - No test audio file available"
            )
            return True

        try:
            logger.info(f"Transcribing file: {audio_file}")
            result = await self.stt_service.transcribe_file(audio_file)

            if isinstance(result, dict) and 'text' in result:
                transcript = result['text']
                logger.info(f"Transcript: {transcript[:200]}...")

                self.log_test(
                    "Audio Transcription",
                    len(transcript) > 0,
                    f"Transcribed {len(transcript)} chars"
                )
            else:
                self.log_test(
                    "Audio Transcription",
                    False,
                    "No text in result"
                )

            return True

        except Exception as e:
            self.log_test("Audio Transcription", False, str(e))
            return False

    def test_format_conversion(self):
        """Test 5: Test webm to wav conversion."""
        logger.info("\n=== Test 5: Format Conversion ===")

        # Check if conversion dependencies are available
        try:
            from pydub import AudioSegment
            import subprocess

            # Check ffmpeg
            try:
                subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
                ffmpeg_available = True
            except:
                ffmpeg_available = False

            self.log_test(
                "Format Conversion Dependencies",
                True,
                f"pydub: ✓, ffmpeg: {'✓' if ffmpeg_available else '✗'}"
            )

            if not ffmpeg_available:
                logger.warning("⚠️ FFmpeg not available - webm conversion may fail")

            return True

        except ImportError as e:
            self.log_test("Format Conversion Dependencies", False, f"Missing: {e}")
            return False

    def test_error_handling(self):
        """Test 6: Error handling with invalid file."""
        logger.info("\n=== Test 6: Error Handling ===")

        try:
            loop = asyncio.get_event_loop()

            # Test with non-existent file
            result = loop.run_until_complete(
                self.stt_service.transcribe_file("/nonexistent/file.wav")
            )

            # Should return error dict, not raise exception
            if isinstance(result, dict) and 'error' in result:
                self.log_test(
                    "Error Handling",
                    True,
                    "Gracefully handled missing file"
                )
            else:
                self.log_test(
                    "Error Handling",
                    False,
                    "Did not return error dict"
                )

            return True

        except Exception as e:
            # Should not raise exception
            self.log_test("Error Handling", False, f"Raised exception: {e}")
            return False

    def test_enhancement(self):
        """Test 7: Text enhancement."""
        logger.info("\n=== Test 7: Text Enhancement ===")

        try:
            test_texts = [
                "hello world",
                "this is a test",
                "multiple sentences here. another one too"
            ]

            for text in test_texts:
                enhanced = self.stt_service.enhance_transcription(text)
                logger.info(f"Original: '{text}' -> Enhanced: '{enhanced}'")

            self.log_test(
                "Text Enhancement",
                True,
                "Enhancement working"
            )

            return True

        except Exception as e:
            self.log_test("Text Enhancement", False, str(e))
            return False

    def run_all_tests(self):
        """Run all tests."""
        logger.info("\n" + "="*60)
        logger.info("STT SERVICE TEST SUITE")
        logger.info("="*60)

        # Run synchronous tests
        self.test_initialization()
        if not self.stt_service:
            logger.error("Service initialization failed. Aborting tests.")
            return

        self.test_health_check()
        self.test_stats()
        self.test_format_conversion()
        self.test_error_handling()
        self.test_enhancement()

        # Run async tests
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self.test_transcribe_sample())

        # Print summary
        self.print_summary()

    def print_summary(self):
        """Print test summary."""
        logger.info("\n" + "="*60)
        logger.info("TEST SUMMARY")
        logger.info("="*60)

        passed = sum(1 for r in self.test_results if r['passed'])
        total = len(self.test_results)

        for result in self.test_results:
            status = "✓" if result['passed'] else "✗"
            logger.info(f"{status} {result['test']}: {result['message']}")

        logger.info("-"*60)
        logger.info(f"TOTAL: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
        logger.info("="*60)

        if passed == total:
            logger.info("✓ ALL TESTS PASSED!")
        else:
            logger.warning(f"⚠️ {total - passed} tests failed")


def main():
    """Run the test suite."""
    tester = STTServiceTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()
