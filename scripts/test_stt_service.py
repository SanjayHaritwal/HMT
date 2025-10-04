#!/usr/bin/env python3
"""
Test STT Service

Quick test to verify STT service is working correctly.
"""

import sys
import asyncio
import os
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.services.audio.stt_service import STTService
import numpy as np
import scipy.io.wavfile as wavfile


async def test_stt_service():
    """Test STT service with synthetic audio."""
    print("\n" + "="*60)
    print(" STT Service Test ".center(60, "="))
    print("="*60)

    # Check for API key
    api_key = os.getenv('OPENAI_API_KEY')
    has_key = bool(api_key)

    print(f"\n1. Environment Check:")
    print(f"   OPENAI_API_KEY: {'✓ Set' if has_key else '✗ Not set'}")

    if not has_key:
        print("\n⚠️  WARNING: OPENAI_API_KEY not set")
        print("   STT will use fallback mode (no actual transcription)")
        print("   Set OPENAI_API_KEY to test real transcription\n")

    # Initialize STT service
    print("\n2. Initializing STT service...")
    try:
        stt = STTService()
        print(f"   ✓ STT service initialized")
        print(f"   - API enabled: {stt.has_api_key}")
        print(f"   - Model: {stt.model}")
        print(f"   - Language: {stt.language}")
    except Exception as e:
        print(f"   ✗ Failed to initialize: {e}")
        return

    # Create test audio file
    print("\n3. Creating test audio file...")
    try:
        # Generate simple beep sound (440Hz sine wave, 1 second)
        sample_rate = 16000
        duration = 1.0
        frequency = 440.0

        t = np.linspace(0, duration, int(sample_rate * duration))
        audio_data = np.sin(2 * np.pi * frequency * t)

        # Convert to int16
        audio_data = (audio_data * 32767).astype(np.int16)

        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
            test_audio_path = tmp.name
            wavfile.write(test_audio_path, sample_rate, audio_data)

        print(f"   ✓ Created test audio: {test_audio_path}")
        print(f"   - Sample rate: {sample_rate} Hz")
        print(f"   - Duration: {duration} seconds")
        print(f"   - File size: {os.path.getsize(test_audio_path)} bytes")
    except Exception as e:
        print(f"   ✗ Failed to create audio: {e}")
        return

    # Test health check
    print("\n4. Running health check...")
    try:
        health = await stt.health_check()
        print(f"   Status: {health['status']}")
        print(f"   - API configured: {health['api_configured']}")
        print(f"   - API accessible: {health['api_accessible']}")
        print(f"   - Preprocessing: {health['preprocessing_enabled']}")
        print(f"   - Fallback: {health['fallback_enabled']}")
    except Exception as e:
        print(f"   ✗ Health check failed: {e}")

    # Test transcription
    print("\n5. Testing transcription...")
    if not has_key:
        print("   ⚠️  Skipping (no API key - would return empty result)")
    else:
        try:
            result = await stt.transcribe_file(test_audio_path)

            print(f"   ✓ Transcription completed")
            print(f"   - Status: {result.get('status', 'unknown')}")
            print(f"   - Text: '{result.get('text', '')}'")
            print(f"   - Language: {result.get('language', 'unknown')}")
            print(f"   - Duration: {result.get('duration', 0):.2f}s")

            if result.get('text'):
                print(f"\n   📝 Transcribed text:")
                print(f"   '{result['text']}'")
            else:
                print(f"\n   ⚠️  No text transcribed (expected for beep sound)")

        except Exception as e:
            print(f"   ✗ Transcription failed: {e}")
            import traceback
            traceback.print_exc()

    # Cleanup
    print("\n6. Cleanup...")
    try:
        os.unlink(test_audio_path)
        print(f"   ✓ Removed test file")
    except Exception as e:
        print(f"   ⚠️  Cleanup warning: {e}")

    # Summary
    print("\n" + "="*60)
    print(" Test Summary ".center(60, "="))
    print("="*60)

    if has_key:
        print("\n✓ STT service test completed")
        print("  Next: Test with real audio recording in Gradio interface")
    else:
        print("\n⚠️  Limited test (no API key)")
        print("  Set OPENAI_API_KEY to enable full transcription")
        print("\n  export OPENAI_API_KEY='your-key-here'")

    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(test_stt_service())
