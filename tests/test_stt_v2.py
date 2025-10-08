#!/usr/bin/env python3
"""
Test STT Service V2

This tests the new STT service to ensure authentication works correctly.
"""

import sys
import asyncio
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s'
)

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import STT Service V2
from backend.services.audio.stt_service_v2 import STTServiceV2


async def test_initialization():
    """Test 1: Service initialization."""
    print("\n" + "="*80)
    print("TEST 1: STT Service V2 Initialization")
    print("="*80)

    try:
        stt = STTServiceV2()
        print("✓ Service initialized successfully")
        return True, stt
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        return False, None


async def test_health_check(stt):
    """Test 2: Health check."""
    print("\n" + "="*80)
    print("TEST 2: Health Check")
    print("="*80)

    try:
        health = stt.health_check()
        print(f"Status: {health['status']}")
        print(f"Message: {health['message']}")

        if health['status'] == 'healthy':
            print("✓ Health check passed")
            return True
        else:
            print(f"✗ Health check failed: {health}")
            return False
    except Exception as e:
        print(f"✗ Health check error: {e}")
        return False


async def test_transcription_with_generated_audio(stt):
    """Test 3: Transcription with generated audio."""
    print("\n" + "="*80)
    print("TEST 3: Transcription with Generated Audio")
    print("="*80)

    try:
        # Try to generate test audio
        from gtts import gTTS
        import tempfile

        text = "This is a test of the speech to text service version two."
        tts = gTTS(text=text, lang='en')

        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
            audio_file = f.name
            tts.save(audio_file)

        print(f"✓ Generated test audio: {audio_file}")
        print(f"  Expected text: '{text}'")

        # Transcribe
        result = await stt.transcribe_audio(audio_file)

        print(f"\nTranscription result:")
        print(f"  Status: {result['status']}")
        print(f"  Text: {result.get('text', '')}")
        print(f"  Error: {result.get('error', 'None')}")

        # Cleanup
        import os
        os.unlink(audio_file)

        if result['status'] == 'success':
            print("✓ Transcription successful")
            return True
        else:
            print(f"✗ Transcription failed: {result.get('error')}")
            return False

    except ImportError:
        print("⊘ gTTS not installed, skipping audio generation test")
        print("  Install with: pip install gtts")
        return None
    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests."""
    print("\n" + "="*80)
    print("STT SERVICE V2 TEST SUITE")
    print("="*80)

    results = {}

    # Test 1: Initialization
    success, stt = await test_initialization()
    results['initialization'] = success

    if not success:
        print("\n✗ Cannot continue - initialization failed")
        return 1

    # Test 2: Health check
    results['health_check'] = await test_health_check(stt)

    # Test 3: Transcription
    results['transcription'] = await test_transcription_with_generated_audio(stt)

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)

    for test_name, result in results.items():
        if result is None:
            status = "⊘ SKIP"
        elif result:
            status = "✓ PASS"
        else:
            status = "✗ FAIL"
        print(f"{status:8s} - {test_name}")

    # Check if critical tests passed
    critical_tests = ['initialization', 'health_check']
    critical_passed = all(results.get(t, False) for t in critical_tests)

    if critical_passed:
        print("\n✓ Critical tests passed - STT Service V2 is ready!")
        if results.get('transcription') is None:
            print("\nNote: Install gTTS to test full transcription:")
            print("  pip install gtts")
        return 0
    else:
        print("\n✗ Critical tests failed - please check errors above")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
