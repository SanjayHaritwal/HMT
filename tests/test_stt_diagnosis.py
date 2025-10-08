"""
STT Service Diagnosis Tool

This script tests the STT service to identify why transcription is failing.
"""

import os
import sys
import asyncio
import logging
from pathlib import Path
from dotenv import load_dotenv

# Setup logging to see everything
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment with override
env_path = project_root / '.env'
logger.info(f"Loading environment from: {env_path}")
load_dotenv(env_path, override=True)

# Check API key
openai_key = os.getenv('OPENAI_API_KEY')
logger.info(f"OpenAI API Key loaded: {openai_key[:20] if openai_key else 'NOT FOUND'}... (length: {len(openai_key) if openai_key else 0})")

# Import STT service
try:
    from backend.services.audio.stt_service import STTService
    logger.info("✓ STT Service imported successfully")
except Exception as e:
    logger.error(f"✗ Failed to import STT Service: {e}")
    sys.exit(1)


async def test_stt_initialization():
    """Test STT service initialization."""
    print("\n" + "="*70)
    print("TEST 1: STT Service Initialization")
    print("="*70)

    try:
        stt = STTService()
        print(f"✓ STT Service initialized")
        print(f"  Has API key: {stt.has_api_key}")
        print(f"  Model: {stt.model}")
        print(f"  Language: {stt.language}")
        print(f"  Preprocessing enabled: {stt.enable_preprocessing}")

        # Check health
        health = await stt.health_check()
        print(f"\n✓ Health check:")
        for key, value in health.items():
            print(f"  {key}: {value}")

        return True
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        logger.exception("Full error:")
        return False


async def test_stt_api_direct():
    """Test OpenAI Whisper API directly."""
    print("\n" + "="*70)
    print("TEST 2: Direct Whisper API Test")
    print("="*70)

    import aiohttp

    if not openai_key:
        print("✗ No API key available")
        return False

    # Create a minimal test audio (silence)
    # This is a valid 1-second MP3 file (base64 encoded)
    import base64
    import io

    # Minimal valid MP3 (silence)
    mp3_b64 = "//uQxAAAAAAAAAAAAAAAAAAAAAAAWGluZwAAAA8AAAACAAADhAC6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urr/////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////AAAAAExBTUUzLjEwMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//sQxAADwAABpAAAACAAADSAAAAETEFNRTMuMTAwVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV"

    audio_data = base64.b64decode(mp3_b64)

    url = "https://api.openai.com/v1/audio/transcriptions"
    headers = {
        "Authorization": f"Bearer {openai_key}"
    }

    data = aiohttp.FormData()
    data.add_field('file', audio_data, filename='test.mp3', content_type='audio/mp3')
    data.add_field('model', 'whisper-1')
    data.add_field('language', 'en')

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=data, timeout=aiohttp.ClientTimeout(total=30)) as response:
                status = response.status
                text = await response.text()

                print(f"API Response Status: {status}")

                if status == 200:
                    import json
                    result = json.loads(text)
                    print(f"✓ Whisper API works!")
                    print(f"  Response: {result}")
                    return True
                else:
                    print(f"✗ Whisper API failed")
                    print(f"  Error: {text}")
                    return False
    except Exception as e:
        print(f"✗ Request failed: {e}")
        logger.exception("Full error:")
        return False


async def test_stt_with_audio():
    """Test STT service with actual audio transcription."""
    print("\n" + "="*70)
    print("TEST 3: STT Service Audio Transcription")
    print("="*70)

    try:
        stt = STTService()

        # Create test audio data
        import base64
        mp3_b64 = "//uQxAAAAAAAAAAAAAAAAAAAAAAAWGluZwAAAA8AAAACAAADhAC6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urr/////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////AAAAAExBTUUzLjEwMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//sQxAADwAABpAAAACAAADSAAAAETEFNRTMuMTAwVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV"
        audio_data = base64.b64decode(mp3_b64)

        print(f"Testing with audio data: {len(audio_data)} bytes")

        result = await stt.transcribe_audio(
            audio_data=audio_data,
            audio_format='mp3'
        )

        print(f"✓ Transcription successful!")
        print(f"  Text: {result.get('text', '')}")
        print(f"  Status: {result.get('status', '')}")
        print(f"  Duration: {result.get('duration', 0)} seconds")

        return True

    except Exception as e:
        print(f"✗ Transcription failed: {e}")
        logger.exception("Full error:")
        return False


async def test_frontend_simulation():
    """Simulate what the frontend does."""
    print("\n" + "="*70)
    print("TEST 4: Frontend Audio Recording Simulation")
    print("="*70)

    print("This test simulates the interview app recording workflow:")
    print("1. Record audio (simulated with test file)")
    print("2. Save to temp file")
    print("3. Call STT service")
    print("4. Check result")

    import tempfile
    import base64

    try:
        # Create temp audio file
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
            mp3_b64 = "//uQxAAAAAAAAAAAAAAAAAAAAAAAWGluZwAAAA8AAAACAAADhAC6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urq6urr/////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////AAAAAExBTUUzLjEwMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//sQxAADwAABpAAAACAAADSAAAAETEFNRTMuMTAwVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV"
            audio_data = base64.b64decode(mp3_b64)
            f.write(audio_data)
            temp_file = f.name

        print(f"✓ Created temp audio file: {temp_file}")
        print(f"  File size: {os.path.getsize(temp_file)} bytes")

        # Call STT service
        stt = STTService()
        result = await stt.transcribe_file(temp_file)

        print(f"\n✓ STT transcribe_file completed")
        print(f"  Text: {result.get('text', '')}")
        print(f"  Status: {result.get('status', '')}")
        print(f"  Error: {result.get('error', 'None')}")

        # Cleanup
        os.unlink(temp_file)

        return True

    except Exception as e:
        print(f"✗ Frontend simulation failed: {e}")
        logger.exception("Full error:")
        return False


async def main():
    """Run all diagnostic tests."""
    print("\n" + "="*70)
    print("STT SERVICE DIAGNOSTIC TOOL")
    print("="*70)

    results = {}

    # Test 1: Initialization
    results['initialization'] = await test_stt_initialization()

    # Test 2: Direct API
    results['api_direct'] = await test_stt_api_direct()

    # Test 3: STT service
    results['stt_service'] = await test_stt_with_audio()

    # Test 4: Frontend simulation
    results['frontend_sim'] = await test_frontend_simulation()

    # Summary
    print("\n" + "="*70)
    print("DIAGNOSTIC SUMMARY")
    print("="*70)

    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status:8s} - {test_name}")

    all_passed = all(results.values())

    if all_passed:
        print("\n✓ All tests passed - STT service is working!")
        print("  If frontend still shows errors, issue is in frontend/interview app integration")
    else:
        print("\n⚠ Some tests failed - see errors above for root cause")

        # Provide specific recommendations
        if not results['initialization']:
            print("\nRecommendation: Check STT service initialization - likely API key issue")
        elif not results['api_direct']:
            print("\nRecommendation: OpenAI Whisper API is not accessible - check API key permissions")
        elif not results['stt_service']:
            print("\nRecommendation: STT service transcribe_audio has bugs - check audio format handling")
        elif not results['frontend_sim']:
            print("\nRecommendation: File-based transcription failing - check file I/O")

    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
