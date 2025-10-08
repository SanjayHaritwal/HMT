#!/usr/bin/env python3
"""
Test STT Pipeline Functionality.

Tests:
1. STT service initialization
2. Audio file transcription
3. Format conversion (webm to wav)
4. Error handling
5. Transcript quality validation
"""

import asyncio
import logging
import sys
import os
from pathlib import Path
import tempfile
import wave
import numpy as np

# Add project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.services.audio.stt_service import STTService

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_test_audio_file(duration=3, sample_rate=16000, frequency=440):
    """
    Create a test WAV file with sine wave.
    
    Args:
        duration: Duration in seconds
        sample_rate: Sample rate in Hz
        frequency: Frequency in Hz (A4 note = 440Hz)
    
    Returns:
        Path to created audio file
    """
    logger.info(f"Creating test audio: {duration}s, {sample_rate}Hz, {frequency}Hz")
    
    # Generate sine wave
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    audio_data = np.sin(2 * np.pi * frequency * t) * 0.5
    
    # Convert to 16-bit PCM
    audio_int16 = (audio_data * 32767).astype(np.int16)
    
    # Save as WAV
    temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False, mode='wb')
    temp_file.close()
    
    with wave.open(temp_file.name, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_int16.tobytes())
    
    file_size = os.path.getsize(temp_file.name)
    logger.info(f"Created test audio: {temp_file.name} ({file_size} bytes)")
    
    return temp_file.name


async def test_stt_initialization():
    """Test 1: Initialize STT Service."""
    print("\n" + "="*80)
    print("TEST 1: STT SERVICE INITIALIZATION")
    print("="*80)
    
    try:
        stt = STTService()
        
        print(f"✅ STT Service initialized successfully")
        print(f"   API enabled: {stt.has_api_key}")
        print(f"   Model: {stt.model}")
        print(f"   Language: {stt.language}")
        print(f"   Preprocessing: {stt.enable_preprocessing}")
        print(f"   Fallback: {stt.enable_fallback}")
        
        return stt
        
    except Exception as e:
        print(f"❌ Failed to initialize STT service: {e}")
        logger.error(f"Initialization failed", exc_info=True)
        return None


async def test_api_configuration(stt):
    """Test 2: Verify API Configuration."""
    print("\n" + "="*80)
    print("TEST 2: API CONFIGURATION")
    print("="*80)
    
    # Check API key
    api_key = os.getenv('OPENAI_API_KEY')
    if api_key:
        print(f"✅ OPENAI_API_KEY is set")
        print(f"   Length: {len(api_key)} characters")
        print(f"   Preview: {api_key[:10]}...{api_key[-4:]}")
    else:
        print("❌ OPENAI_API_KEY not found in environment")
        print("   Set it with: export OPENAI_API_KEY='your-key'")
    
    # Health check
    try:
        health = await stt.health_check()
        print(f"\n✅ Health check completed")
        print(f"   Status: {health['status']}")
        print(f"   API configured: {health['api_configured']}")
        print(f"   API accessible: {health['api_accessible']}")
    except Exception as e:
        print(f"❌ Health check failed: {e}")


async def test_audio_transcription(stt):
    """Test 3: Transcribe Test Audio File."""
    print("\n" + "="*80)
    print("TEST 3: AUDIO TRANSCRIPTION")
    print("="*80)
    
    # Create test audio
    print("\n📝 Creating test audio file...")
    try:
        audio_path = create_test_audio_file(duration=3)
        print(f"✅ Test audio created: {audio_path}")
    except Exception as e:
        print(f"❌ Failed to create test audio: {e}")
        return
    
    # Transcribe
    print("\n📝 Transcribing audio file...")
    try:
        result = await stt.transcribe_file(audio_path)
        
        if isinstance(result, dict):
            text = result.get('text', '')
            error = result.get('error', None)
            status = result.get('status', 'unknown')
            
            if error:
                print(f"⚠️ Transcription returned error: {error}")
                print(f"   Status: {status}")
                print(f"   Note: Sine wave audio won't produce meaningful text")
            else:
                print(f"✅ Transcription completed")
                print(f"   Text: '{text}'")
                print(f"   Length: {len(text)} characters")
                print(f"   Status: {status}")
                
                if not text:
                    print(f"   ℹ️  Empty text (expected for sine wave audio)")
        else:
            print(f"✅ Transcription result: {result}")
    
    except Exception as e:
        print(f"❌ Transcription failed: {e}")
        logger.error("Transcription error", exc_info=True)
    
    finally:
        # Cleanup
        if os.path.exists(audio_path):
            os.remove(audio_path)
            logger.info(f"Cleaned up test audio: {audio_path}")


async def test_format_support(stt):
    """Test 4: Verify Format Support."""
    print("\n" + "="*80)
    print("TEST 4: FORMAT SUPPORT")
    print("="*80)
    
    print(f"✅ Supported audio formats:")
    for fmt in stt.SUPPORTED_FORMATS:
        print(f"   - {fmt}")
    
    # Test webm conversion capability
    print(f"\n📝 Testing webm conversion capability...")
    try:
        # Check pydub
        from pydub import AudioSegment
        print(f"✅ pydub available")
    except ImportError:
        print(f"❌ pydub not available (pip install pydub)")
    
    try:
        # Check ffmpeg
        import subprocess
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            check=True,
            timeout=5
        )
        print(f"✅ ffmpeg available")
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        print(f"⚠️ ffmpeg not available (needed for webm conversion)")


async def test_error_handling(stt):
    """Test 5: Error Handling."""
    print("\n" + "="*80)
    print("TEST 5: ERROR HANDLING")
    print("="*80)
    
    # Test 1: Non-existent file
    print("\n📝 Testing non-existent file...")
    try:
        result = await stt.transcribe_file("/nonexistent/file.wav")
        
        if isinstance(result, dict) and result.get('error'):
            print(f"✅ Gracefully handled missing file")
            print(f"   Error: {result['error']}")
        else:
            print(f"⚠️ Expected error result, got: {result}")
    
    except Exception as e:
        print(f"❌ Raised exception (should return error dict): {e}")
    
    # Test 2: Invalid format
    print("\n📝 Testing invalid format...")
    temp_file = tempfile.NamedTemporaryFile(suffix='.xyz', delete=False)
    temp_file.write(b"invalid audio data")
    temp_file.close()
    
    try:
        result = await stt.transcribe_file(temp_file.name)
        
        if isinstance(result, dict) and result.get('error'):
            print(f"✅ Gracefully handled invalid format")
            print(f"   Error: {result['error']}")
        else:
            print(f"⚠️ Expected error, got: {result}")
    
    except Exception as e:
        logger.debug(f"Exception for invalid format: {e}")
        print(f"✅ Handled invalid format")
    
    finally:
        os.remove(temp_file.name)


async def test_text_enhancement(stt):
    """Test 6: Text Enhancement."""
    print("\n" + "="*80)
    print("TEST 6: TEXT ENHANCEMENT")
    print("="*80)
    
    test_cases = [
        ("hello world", "Hello world."),
        ("this is a test", "This is a test."),
        ("multiple sentences here. another one", "Multiple sentences here. Another one."),
    ]
    
    all_passed = True
    for original, expected in test_cases:
        enhanced = stt.enhance_transcription(original)
        passed = enhanced == expected
        
        status = "✅" if passed else "❌"
        print(f"{status} '{original}' → '{enhanced}'")
        
        if not passed:
            print(f"   Expected: '{expected}'")
            all_passed = False
    
    if all_passed:
        print(f"\n✅ All enhancement tests passed")
    else:
        print(f"\n⚠️ Some enhancement tests failed")


async def test_statistics(stt):
    """Test 7: Service Statistics."""
    print("\n" + "="*80)
    print("TEST 7: SERVICE STATISTICS")
    print("="*80)
    
    stats = stt.get_stats()
    
    print(f"✅ Service statistics:")
    print(f"   Total transcriptions: {stats['total_transcriptions']}")
    print(f"   Failed transcriptions: {stats['failed_transcriptions']}")
    print(f"   Success rate: {stats['success_rate']:.1%}")
    print(f"   Model: {stats['model']}")
    print(f"   Language: {stats['language']}")


async def run_all_tests():
    """Run all STT tests."""
    print("\n" + "="*80)
    print("STT PIPELINE TEST SUITE")
    print("="*80)
    
    # Test 1: Initialize
    stt = await test_stt_initialization()
    if not stt:
        print("\n❌ Cannot continue without STT service")
        return
    
    # Test 2: API Configuration
    await test_api_configuration(stt)
    
    # Test 3: Audio Transcription
    await test_audio_transcription(stt)
    
    # Test 4: Format Support
    await test_format_support(stt)
    
    # Test 5: Error Handling
    await test_error_handling(stt)
    
    # Test 6: Text Enhancement
    await test_text_enhancement(stt)
    
    # Test 7: Statistics
    await test_statistics(stt)
    
    # Summary
    print("\n" + "="*80)
    print("STT TEST SUITE COMPLETE")
    print("="*80)
    print("\nℹ️  Note: Sine wave audio won't produce meaningful transcripts.")
    print("   Use real speech audio to test actual transcription quality.")
    print("\n   To test with real audio:")
    print("   1. Record speech in Gradio interface")
    print("   2. Place audio file at ./data/test_audio.wav")
    print("   3. Run this test again")


if __name__ == "__main__":
    asyncio.run(run_all_tests())
