"""Diagnostic tests for LLM client with gpt-5-mini."""
import asyncio
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.services.llm.client import LLMClient

async def test_basic_completion():
    """Test basic completion without JSON mode and without temperature (for gpt-5-mini)."""
    print("=" * 80)
    print("TEST 1: Basic Completion (gpt-5-mini reasoning model)")
    print("=" * 80)

    try:
        client = LLMClient(model="gpt-5-mini")
        print(f"✓ Client initialized")
        print(f"  Model: {client.model}")
        print(f"  Note: gpt-5-mini is a reasoning model (needs 2000+ tokens)")
        if client.openai_api_key:
            print(f"  API Key: {client.openai_api_key[:20]}...")
        else:
            print("  API Key: NOT SET")

        response = await client.complete(
            system_prompt="You are a helpful assistant.",
            user_prompt="Say hello in one sentence.",
            response_format=None,  # No JSON mode
            temperature=None,  # Don't override - use model default (1.0 for gpt-5-mini)
            max_tokens=3000  # INCREASED from 50 for reasoning model overhead
        )
        print(f"✅ SUCCESS")
        print(f"Response: {response}")
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_json_mode():
    """Test JSON mode completion with default temperature for gpt-5-mini."""
    print("\n" + "=" * 80)
    print("TEST 2: JSON Mode Completion")
    print("=" * 80)

    try:
        client = LLMClient(model="gpt-5-mini")
        print(f"  Note: gpt-5-mini is a reasoning model (needs 2000+ tokens)")

        response = await client.complete_json(
            system_prompt="You are a helpful assistant.",
            user_prompt="Return JSON with one key 'greeting' containing a hello message.",
            temperature=None,  # Don't override - use model default
            max_tokens=3000  # INCREASED from 100 for reasoning model overhead
        )
        print(f"✅ SUCCESS")
        print(f"Response: {response}")
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_with_response_format():
    """Test with explicit response_format parameter and default temperature."""
    print("\n" + "=" * 80)
    print("TEST 3: Explicit response_format Parameter")
    print("=" * 80)

    try:
        client = LLMClient(model="gpt-5-mini")
        print(f"  Note: gpt-5-mini is a reasoning model (needs 2000+ tokens)")

        response = await client.complete(
            system_prompt="You are a helpful assistant that responds in JSON.",
            user_prompt="Return JSON: {\"status\": \"ok\", \"message\": \"hello\"}",
            response_format={"type": "json_object"},
            temperature=None,  # Don't override - use model default
            max_tokens=3000  # INCREASED from 100 for reasoning model overhead
        )
        print(f"✅ SUCCESS")
        print(f"Response: {response}")
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        print(f"   This might indicate gpt-5-mini doesn't support response_format")
        return False

async def test_model_availability():
    """Test if model is available via API."""
    print("\n" + "=" * 80)
    print("TEST 4: Model Availability Check")
    print("=" * 80)

    import aiohttp

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ No API key found")
        return False

    print(f"✓ API Key found: {api_key[:20]}...")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        async with aiohttp.ClientSession() as session:
            print("  Fetching available models from OpenAI API...")
            async with session.get("https://api.openai.com/v1/models", headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    models = [m["id"] for m in data.get("data", [])]

                    print(f"  ✓ Retrieved {len(models)} models")

                    # Check for gpt-5-mini
                    if "gpt-5-mini" in models:
                        print(f"✅ gpt-5-mini IS AVAILABLE")
                        return True
                    else:
                        print(f"❌ gpt-5-mini NOT FOUND")
                        print(f"\n  Available GPT models:")
                        gpt_models = [m for m in models if "gpt" in m.lower()]
                        for model in sorted(gpt_models)[:20]:
                            print(f"    - {model}")

                        # Check for similar models
                        print(f"\n  💡 Suggested alternatives:")
                        if "gpt-4o-mini" in models:
                            print(f"    - gpt-4o-mini (fast, cost-effective)")
                        if "gpt-4o" in models:
                            print(f"    - gpt-4o (more capable)")
                        if "gpt-4-turbo" in models:
                            print(f"    - gpt-4-turbo")

                        return False
                elif response.status == 401:
                    error_text = await response.text()
                    print(f"❌ Authentication failed (401)")
                    print(f"   Error: {error_text}")
                    print(f"   Your API key may be invalid or expired")
                    return False
                else:
                    error_text = await response.text()
                    print(f"❌ API request failed: {response.status}")
                    print(f"   Response: {error_text}")
                    return False
    except Exception as e:
        print(f"❌ Error checking models: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_gpt4o_mini_fallback():
    """Test with gpt-4o-mini as fallback."""
    print("\n" + "=" * 80)
    print("TEST 5: gpt-4o-mini Fallback Test")
    print("=" * 80)

    try:
        client = LLMClient(model="gpt-4o-mini")
        print(f"✓ Client initialized with gpt-4o-mini")
        print(f"  Note: gpt-4o-mini is NOT a reasoning model (500 tokens sufficient)")

        response = await client.complete(
            system_prompt="You are a helpful assistant.",
            user_prompt="Say hello in one sentence.",
            response_format=None,
            temperature=0.7,
            max_tokens=1000  # Reasonable for non-reasoning model
        )
        print(f"✅ SUCCESS with gpt-4o-mini")
        print(f"Response: {response}")
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        return False

async def main():
    """Run all diagnostic tests."""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " LLM CLIENT DIAGNOSTIC TESTS FOR gpt-5-mini ".center(78) + "║")
    print("╚" + "=" * 78 + "╝")
    print("\n")

    results = []

    # Test 4 first - check if model exists
    results.append(("Model Availability", await test_model_availability()))

    # If model exists, run other tests
    if results[0][1]:
        print("\n✅ Model is available, proceeding with functionality tests...")
        results.append(("Basic Completion", await test_basic_completion()))
        results.append(("JSON Mode", await test_json_mode()))
        results.append(("Response Format", await test_with_response_format()))
    else:
        print("\n⚠️  gpt-5-mini not available, testing with gpt-4o-mini fallback...")
        results.append(("gpt-4o-mini Fallback", await test_gpt4o_mini_fallback()))

        if results[-1][1]:
            print("\n💡 RECOMMENDATION: Update your code to use 'gpt-4o-mini' instead of 'gpt-5-mini'")

    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")

    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\nTotal: {passed}/{total} tests passed")

    if not results[0][1]:
        print("\n" + "!" * 80)
        print("CRITICAL ISSUE IDENTIFIED:")
        print("!" * 80)
        print("\ngpt-5-mini model is NOT available in your OpenAI account.")
        print("\nPossible reasons:")
        print("  1. Model name is incorrect (OpenAI may not have released 'gpt-5-mini' yet)")
        print("  2. You don't have access to this model (beta/preview program)")
        print("  3. Your API key doesn't have the required permissions")
        print("\nRECOMMENDED ACTIONS:")
        print("  1. Use 'gpt-4o-mini' instead (verified to work)")
        print("  2. Check OpenAI documentation for current model names")
        print("  3. Verify your API key at https://platform.openai.com/api-keys")
        print("!" * 80)

    return results

if __name__ == "__main__":
    results = asyncio.run(main())

    # Exit with appropriate code
    total = len(results)
    passed = sum(1 for _, p in results if p)
    sys.exit(0 if passed == total else 1)
