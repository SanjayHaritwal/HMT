"""
STT Service Diagnostic Script.

Quick diagnostic to check STT service configuration and readiness.
"""

import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

print("=" * 60)
print("STT SERVICE DIAGNOSTICS")
print("=" * 60)

# Check 1: OpenAI API Key
print("\n1. OpenAI API Key Configuration:")
api_key = os.getenv('OPENAI_API_KEY')
if api_key:
    print(f"   ✓ API key is set: {api_key[:10]}...{api_key[-4:]}")
else:
    print("   ✗ API key NOT set!")
    print("   → Set OPENAI_API_KEY environment variable")

# Check 2: Dependencies
print("\n2. Required Dependencies:")

try:
    import aiohttp
    print("   ✓ aiohttp")
except ImportError:
    print("   ✗ aiohttp - pip install aiohttp")

try:
    import aiofiles
    print("   ✓ aiofiles")
except ImportError:
    print("   ✗ aiofiles - pip install aiofiles")

try:
    from pydub import AudioSegment
    print("   ✓ pydub")
except ImportError:
    print("   ✗ pydub - pip install pydub")

try:
    import subprocess
    result = subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
    print("   ✓ ffmpeg")
except:
    print("   ⚠ ffmpeg - install ffmpeg for audio conversion")

# Check 3: STT Service Initialization
print("\n3. STT Service Initialization:")
try:
    from backend.services.audio.stt_service import STTService
    stt_service = STTService()
    print(f"   ✓ Service initialized")
    print(f"   - API enabled: {stt_service.has_api_key}")
    print(f"   - Model: {stt_service.model}")
    print(f"   - Language: {stt_service.language}")
    print(f"   - Preprocessing: {stt_service.enable_preprocessing}")
except Exception as e:
    print(f"   ✗ Initialization failed: {e}")

# Check 4: Supported formats
print("\n4. Supported Audio Formats:")
try:
    print(f"   {', '.join(stt_service.SUPPORTED_FORMATS)}")
except:
    print("   Unable to retrieve")

# Check 5: Test files
print("\n5. Test Audio Files:")
test_paths = [
    "./data/test_audio.wav",
    "./test_audio.wav",
    "/tmp/test_audio.wav"
]
found_test_files = []
for path in test_paths:
    if os.path.exists(path):
        size = os.path.getsize(path)
        print(f"   ✓ {path} ({size} bytes)")
        found_test_files.append(path)
    else:
        print(f"   - {path} (not found)")

if not found_test_files:
    print("\n   ℹ️  No test files found. You can:")
    print("      - Record audio in the Gradio interface")
    print("      - Place a test file at ./data/test_audio.wav")

print("\n" + "=" * 60)
print("DIAGNOSTIC COMPLETE")
print("=" * 60)

# Summary
print("\nRECOMMENDATIONS:")
if not api_key:
    print("  • Set OPENAI_API_KEY in your environment")
    print("    export OPENAI_API_KEY='your-key-here'")

try:
    import subprocess
    subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
except:
    print("  • Install ffmpeg for audio format conversion:")
    print("    - Ubuntu/Debian: sudo apt install ffmpeg")
    print("    - macOS: brew install ffmpeg")
    print("    - Windows: Download from ffmpeg.org")

print("\nTo test STT service:")
print("  python tests/test_stt_service.py")
print("\nTo run the enhanced interview app:")
print("  python frontend/interview_app_enhanced.py")
print()
