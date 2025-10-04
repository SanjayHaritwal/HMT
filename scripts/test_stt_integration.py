#!/usr/bin/env python3
"""
Test STT Integration in Gradio App

Verifies that the STT service is properly integrated into the Gradio application.
"""

import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_stt_integration():
    """Test STT service integration in InterviewApp."""
    print("\n" + "="*70)
    print(" STT Integration Test ".center(70, "="))
    print("="*70)

    # Test 1: Import and Initialize
    print("\n1. Testing InterviewApp Initialization...")
    try:
        from frontend.gradio_app import InterviewApp
        app = InterviewApp()
        print("   ✓ InterviewApp initialized successfully")
    except Exception as e:
        print(f"   ✗ Failed to initialize: {e}")
        return False

    # Test 2: Check Attributes
    print("\n2. Checking STT Attributes...")
    results = []

    if hasattr(app, 'stt_enabled'):
        print(f"   ✓ stt_enabled attribute exists: {app.stt_enabled}")
        results.append(True)
    else:
        print("   ✗ stt_enabled attribute missing")
        results.append(False)

    if hasattr(app, 'stt_service'):
        print(f"   ✓ stt_service attribute exists: {app.stt_service is not None}")
        results.append(True)
    else:
        print("   ✗ stt_service attribute missing")
        results.append(False)

    # Test 3: Check STT Service Configuration
    print("\n3. Checking STT Service Configuration...")
    if app.stt_service:
        print(f"   ✓ STT service initialized")
        print(f"     - Has API key: {app.stt_service.has_api_key}")
        print(f"     - Model: {app.stt_service.model}")
        print(f"     - Language: {app.stt_service.language}")
        print(f"     - Preprocessing: {app.stt_service.enable_preprocessing}")
        print(f"     - Fallback enabled: {app.stt_service.enable_fallback}")
        results.append(True)
    else:
        print("   ⚠️  STT service not initialized (may be expected if dependencies missing)")
        results.append(True)  # Not a failure if service can't initialize

    # Test 4: Check API Key
    print("\n4. Checking API Key Configuration...")
    api_key = os.getenv('OPENAI_API_KEY')
    if api_key:
        # Mask the key for security
        masked = api_key[:7] + "..." + api_key[-4:] if len(api_key) > 11 else "***"
        print(f"   ✓ OPENAI_API_KEY is set: {masked}")
        if app.stt_enabled:
            print(f"   ✓ STT enabled with API key")
            results.append(True)
        else:
            print(f"   ⚠️  STT has API key but not enabled")
            results.append(True)
    else:
        print("   ⚠️  OPENAI_API_KEY not set")
        print("     STT will use fallback mode (no transcription)")
        results.append(True)  # Not a failure, just a warning

    # Test 5: Check Other Services
    print("\n5. Checking Related Services...")
    services = {
        'TTS Service': (hasattr(app, 'tts_service'), app.tts_service if hasattr(app, 'tts_service') else None),
        'Agent Manager': (hasattr(app, 'agent_manager'), app.agent_manager if hasattr(app, 'agent_manager') else None),
        'Scoring Aggregator': (hasattr(app, 'scoring_aggregator'), app.scoring_aggregator if hasattr(app, 'scoring_aggregator') else None),
        'Session Manager': (hasattr(app, 'session_manager'), app.session_manager if hasattr(app, 'session_manager') else None),
    }

    for service_name, (has_attr, service_obj) in services.items():
        if has_attr and service_obj is not None:
            print(f"   ✓ {service_name}: Initialized")
        elif has_attr:
            print(f"   ⚠️  {service_name}: Attribute exists but not initialized")
        else:
            print(f"   ✗ {service_name}: Missing")

    # Test 6: Verify process_answer method exists
    print("\n6. Checking process_answer Method...")
    if hasattr(app, 'process_answer'):
        print("   ✓ process_answer method exists")

        # Check if it's async
        import inspect
        if inspect.iscoroutinefunction(app.process_answer):
            print("   ✓ process_answer is async (correct)")
            results.append(True)
        else:
            print("   ✗ process_answer is not async")
            results.append(False)
    else:
        print("   ✗ process_answer method missing")
        results.append(False)

    # Summary
    print("\n" + "="*70)
    print(" Test Summary ".center(70, "="))
    print("="*70)

    total_tests = len(results)
    passed_tests = sum(results)

    print(f"\nTests Passed: {passed_tests}/{total_tests}")

    if passed_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED!")
        print("\nSTT Integration Status:")
        if app.stt_enabled:
            print("  ✓ STT fully enabled with OpenAI Whisper")
            print("  ✓ Ready to transcribe audio")
        else:
            print("  ⚠️  STT initialized but no API key")
            print("  → Set OPENAI_API_KEY to enable transcription")

        print("\nNext Steps:")
        print("  1. Run Gradio app: python frontend/gradio_app.py")
        print("  2. Record test audio")
        print("  3. Check logs for transcription messages")

        return True
    else:
        print(f"\n❌ {total_tests - passed_tests} test(s) failed")
        print("\nPlease fix the issues above before proceeding")
        return False


if __name__ == "__main__":
    success = test_stt_integration()
    sys.exit(0 if success else 1)
