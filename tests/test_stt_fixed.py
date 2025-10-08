"""
Test STT service with fixes applied.
"""

import os
import sys
import asyncio
import logging
from pathlib import Path
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add project root
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load env
load_dotenv(project_root / '.env', override=True)

from backend.services.audio.stt_service import STTService


async def generate_test_audio():
    """Generate a simple test audio file using text-to-speech."""
    import tempfile

    # Try to use text-to-speech to generate real audio
    try:
        from gtts import gTTS

        text = "Hello, this is a test of the speech to text service."
        tts = gTTS(text=text, lang='en')

        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
            tts.save(f.name)
            logger.info(f"✓ Generated test audio: {f.name}")
            return f.name, text
    except ImportError:
        logger.warning("gTTS not available, will test with webm from user recording")
        return None, None


async def test_stt_with_generated_audio():
    """Test STT with generated audio."""
    print("\n" + "="*70)
    print("STT SERVICE TEST (With Fixes)")
    print("="*70)

    # Generate test audio
    audio_file, expected_text = await generate_test_audio()

    if not audio_file:
        print("⊘ Skipping generated audio test (gTTS not installed)")
        print("  To install: pip install gtts")
        return False

    try:
        # Initialize STT service
        stt = STTService()
        print(f"\n✓ STT Service initialized")
        print(f"  Preprocessing: {stt.enable_preprocessing}")
        print(f"  Model: {stt.model}")

        # Transcribe
        print(f"\nTranscribing: {audio_file}")
        print(f"Expected text: '{expected_text}'")

        result = await stt.transcribe_file(audio_file)

        print(f"\nResult:")
        print(f"  Status: {result.get('status', '')}")
        print(f"  Text: '{result.get('text', '')}'")
        print(f"  Error: {result.get('error', 'None')}")

        # Cleanup
        os.unlink(audio_file)

        # Check if successful
        if result.get('status') != 'failed' and result.get('text'):
            print(f"\n✓ SUCCESS - Transcription working!")
            return True
        else:
            print(f"\n✗ FAILED - No transcript generated")
            return False

    except Exception as e:
        logger.exception(f"Test failed: {e}")
        if audio_file and os.path.exists(audio_file):
            os.unlink(audio_file)
        return False


async def test_stt_basic():
    """Test basic STT service without audio file."""
    print("\n" + "="*70)
    print("BASIC STT SERVICE TEST")
    print("="*70)

    try:
        stt = STTService()

        print(f"✓ Service initialized")
        print(f"  API Key: {'Present' if stt.has_api_key else 'Missing'}")
        print(f"  Preprocessing: {stt.enable_preprocessing}")

        # Health check
        health = await stt.health_check()
        print(f"\n✓ Health check:")
        for key, value in health.items():
            status = "✓" if value else "✗"
            print(f"  {status} {key}: {value}")

        return health['status'] == 'healthy'

    except Exception as e:
        print(f"✗ Failed: {e}")
        return False


async def main():
    """Run tests."""
    results = {}

    # Test 1: Basic initialization
    results['basic'] = await test_stt_basic()

    # Test 2: With audio (if possible)
    results['audio'] = await test_stt_with_generated_audio()

    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    for test_name, passed in results.items():
        if passed is not None:
            status = "✓ PASS" if passed else "✗ FAIL"
            print(f"{status} - {test_name}")

    all_passed = all(v for v in results.values() if v is not None)

    if all_passed:
        print("\n✓ STT service is working correctly!")
        print("\nNext steps:")
        print("1. Test in interview app with real recording")
        print("2. Verify transcripts are generated correctly")
    else:
        print("\n⚠ Some tests failed")
        print("\nIf audio test failed but API test passed:")
        print("- The API key is valid")
        print("- Issue is with audio format/processing")
        print("- Install gTTS to test: pip install gtts")

    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
