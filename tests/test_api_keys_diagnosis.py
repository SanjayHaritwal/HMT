"""
Comprehensive API Key Diagnosis Tool

This script diagnoses API key issues for:
1. OpenRouter API key validation
2. OpenAI API key validation
3. Model availability testing
4. Request format verification
"""

import os
import sys
import json
import asyncio
import aiohttp
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
env_path = project_root / '.env'
if env_path.exists():
    print(f"Loading environment from: {env_path}")
    load_dotenv(env_path)
    print("✓ Environment variables loaded\n")
else:
    print(f"⚠ Warning: .env file not found at {env_path}\n")


def check_env_keys():
    """Check if API keys are present and properly formatted."""
    print("\n" + "="*70)
    print("STEP 1: Environment Variable Check")
    print("="*70)

    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    results = {}

    # Check OpenRouter key
    if openrouter_key:
        prefix = openrouter_key[:15] if len(openrouter_key) > 15 else openrouter_key
        length = len(openrouter_key)
        starts_correctly = openrouter_key.startswith("sk-or-v1-")

        print(f"\n✓ OPENROUTER_API_KEY found")
        print(f"  Prefix: {prefix}...")
        print(f"  Length: {length} characters")
        print(f"  Format: {'✓ Valid' if starts_correctly else '✗ Invalid - should start with sk-or-v1-'}")

        results['openrouter'] = {
            'present': True,
            'valid_format': starts_correctly,
            'length': length,
            'key': openrouter_key
        }
    else:
        print(f"\n✗ OPENROUTER_API_KEY not found in environment")
        results['openrouter'] = {'present': False}

    # Check OpenAI key
    if openai_key:
        prefix = openai_key[:10] if len(openai_key) > 10 else openai_key
        length = len(openai_key)
        starts_correctly = openai_key.startswith("sk-")

        print(f"\n✓ OPENAI_API_KEY found")
        print(f"  Prefix: {prefix}...")
        print(f"  Length: {length} characters")
        print(f"  Format: {'✓ Valid' if starts_correctly else '✗ Invalid - should start with sk-'}")

        results['openai'] = {
            'present': True,
            'valid_format': starts_correctly,
            'length': length,
            'key': openai_key
        }
    else:
        print(f"\n✗ OPENAI_API_KEY not found in environment")
        results['openai'] = {'present': False}

    return results


async def test_openrouter_direct(api_key: str):
    """Test OpenRouter API key with direct HTTP request."""
    print("\n" + "="*70)
    print("STEP 2: Direct OpenRouter API Test")
    print("="*70)

    url = "https://openrouter.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/ahp-humility",
        "X-Title": "AHP Humility Diagnosis"
    }

    # Test with gpt-5-nano
    payload = {
        "model": "openai/gpt-5-nano",
        "messages": [
            {"role": "user", "content": "Say 'API key works' if you receive this."}
        ],
        "max_tokens": 20
    }

    print(f"\nTesting OpenRouter with model: openai/gpt-5-nano")
    print(f"URL: {url}")

    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload, headers=headers) as response:
                status = response.status
                response_text = await response.text()

                print(f"\nResponse Status: {status}")
                print(f"Response Headers: {dict(response.headers)}")

                if status == 200:
                    try:
                        response_json = json.loads(response_text)
                        print(f"\n✓ SUCCESS - OpenRouter API key is VALID")
                        print(f"\nFull Response:")
                        print(json.dumps(response_json, indent=2))

                        # Extract content
                        choices = response_json.get("choices", [])
                        if choices:
                            content = choices[0].get("message", {}).get("content", "")
                            print(f"\n✓ Response Content: {content}")
                            return True
                        else:
                            print(f"\n⚠ Response has no choices")
                            return False

                    except json.JSONDecodeError as e:
                        print(f"\n✗ Failed to parse response as JSON: {e}")
                        print(f"Raw response: {response_text}")
                        return False
                else:
                    print(f"\n✗ FAILED - Status {status}")
                    print(f"\nError Response:")
                    try:
                        error_json = json.loads(response_text)
                        print(json.dumps(error_json, indent=2))
                    except:
                        print(response_text)
                    return False

    except asyncio.TimeoutError:
        print(f"\n✗ Request timed out after 30 seconds")
        return False
    except Exception as e:
        print(f"\n✗ Request failed with exception: {e}")
        return False


async def test_openai_direct(api_key: str):
    """Test OpenAI API key with direct HTTP request."""
    print("\n" + "="*70)
    print("STEP 3: Direct OpenAI API Test")
    print("="*70)

    url = "https://api.openai.com/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "gpt-5-mini",
        "messages": [
            {"role": "user", "content": "Say 'API key works' if you receive this."}
        ],
        "max_tokens": 20
    }

    print(f"\nTesting OpenAI with model: gpt-5-mini")
    print(f"URL: {url}")

    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload, headers=headers) as response:
                status = response.status
                response_text = await response.text()

                print(f"\nResponse Status: {status}")

                if status == 200:
                    try:
                        response_json = json.loads(response_text)
                        print(f"\n✓ SUCCESS - OpenAI API key is VALID")

                        # Extract content
                        choices = response_json.get("choices", [])
                        if choices:
                            content = choices[0].get("message", {}).get("content", "")
                            print(f"✓ Response Content: {content}")

                        # Show usage
                        usage = response_json.get("usage", {})
                        if usage:
                            print(f"✓ Token Usage: {usage}")

                        return True

                    except json.JSONDecodeError as e:
                        print(f"\n✗ Failed to parse response: {e}")
                        return False
                else:
                    print(f"\n✗ FAILED - Status {status}")
                    print(f"\nError Response:")
                    try:
                        error_json = json.loads(response_text)
                        print(json.dumps(error_json, indent=2))

                        # Specific error handling
                        error = error_json.get("error", {})
                        error_type = error.get("type", "")
                        error_code = error.get("code", "")

                        if error_code == "invalid_api_key":
                            print(f"\n⚠ API KEY IS INVALID OR EXPIRED")
                            print(f"  - Generate a new key at: https://platform.openai.com/api-keys")
                        elif status == 429:
                            print(f"\n⚠ RATE LIMIT OR QUOTA EXCEEDED")
                            print(f"  - Check your account limits")

                    except:
                        print(response_text)
                    return False

    except Exception as e:
        print(f"\n✗ Request failed: {e}")
        return False


async def test_alternative_models():
    """Test with alternative models to see what works."""
    print("\n" + "="*70)
    print("STEP 4: Testing Alternative Models on OpenRouter")
    print("="*70)

    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    if not openrouter_key:
        print("\n⊘ Skipping - No OpenRouter key available")
        return

    # Models to test
    models_to_test = [
        "openai/gpt-5-nano",
        "openai/gpt-5-mini",

    ]

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {openrouter_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/ahp-humility",
        "X-Title": "AHP Humility Diagnosis"
    }

    results = {}

    for model in models_to_test:
        print(f"\nTesting: {model}")

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 10
        }

        try:
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    status = response.status

                    if status == 200:
                        response_json = json.loads(await response.text())
                        choices = response_json.get("choices", [])
                        if choices and choices[0].get("message", {}).get("content"):
                            print(f"  ✓ WORKS - Model is available")
                            results[model] = "available"
                        else:
                            print(f"  ⚠ Response but no content")
                            results[model] = "empty_response"
                    else:
                        error_text = await response.text()
                        print(f"  ✗ FAILED - Status {status}")
                        try:
                            error_json = json.loads(error_text)
                            error_msg = error_json.get("error", {}).get("message", "Unknown error")
                            print(f"     Error: {error_msg}")
                        except:
                            pass
                        results[model] = f"failed_{status}"

        except Exception as e:
            print(f"  ✗ Exception: {e}")
            results[model] = "exception"

    # Summary
    print(f"\n" + "-"*70)
    print("Model Availability Summary:")
    print("-"*70)
    for model, status in results.items():
        status_emoji = "✓" if status == "available" else "✗"
        print(f"{status_emoji} {model:35s} - {status}")

    return results


async def main():
    """Run comprehensive diagnosis."""
    print("\n" + "="*70)
    print("API KEY DIAGNOSIS TOOL")
    print("Comprehensive testing for OpenRouter and OpenAI")
    print("="*70)

    # Step 1: Check environment variables
    env_results = check_env_keys()

    # Step 2: Test OpenRouter if key present
    openrouter_works = False
    if env_results.get('openrouter', {}).get('present'):
        if env_results['openrouter'].get('valid_format'):
            openrouter_works = await test_openrouter_direct(
                env_results['openrouter']['key']
            )
        else:
            print("\n⊘ Skipping OpenRouter test - invalid key format")

    # Step 3: Test OpenAI if key present
    openai_works = False
    if env_results.get('openai', {}).get('present'):
        if env_results['openai'].get('valid_format'):
            openai_works = await test_openai_direct(
                env_results['openai']['key']
            )
        else:
            print("\n⊘ Skipping OpenAI test - invalid key format")

    # Step 4: Test alternative models
    await test_alternative_models()

    # Final Summary
    print("\n" + "="*70)
    print("DIAGNOSIS SUMMARY")
    print("="*70)

    print(f"\nOpenRouter Key: ", end="")
    if not env_results.get('openrouter', {}).get('present'):
        print("✗ NOT FOUND")
    elif not env_results['openrouter'].get('valid_format'):
        print("✗ INVALID FORMAT")
    elif openrouter_works:
        print("✓ WORKING")
    else:
        print("✗ NOT WORKING (key invalid or model unavailable)")

    print(f"OpenAI Key: ", end="")
    if not env_results.get('openai', {}).get('present'):
        print("✗ NOT FOUND")
    elif not env_results['openai'].get('valid_format'):
        print("✗ INVALID FORMAT")
    elif openai_works:
        print("✓ WORKING")
    else:
        print("✗ NOT WORKING (key invalid or expired)")

    # Recommendations
    print("\n" + "="*70)
    print("RECOMMENDATIONS")
    print("="*70)

    if not openrouter_works and not openai_works:
        print("\n❌ CRITICAL: No working API keys found")
        print("\nYou need to:")
        if env_results.get('openrouter', {}).get('present'):
            print("1. Verify your OpenRouter key at: https://openrouter.ai/keys")
            print("   - Check if key is active")
            print("   - Verify account has credits")
            print("   - Ensure model 'openai/gpt-5-nano' is accessible")
        else:
            print("1. Get an OpenRouter API key from: https://openrouter.ai/keys")
            print("   - Add credits to your account")
            print("   - Add to .env as: OPENROUTER_API_KEY=sk-or-v1-...")

        if env_results.get('openai', {}).get('present'):
            print("2. Generate a new OpenAI key at: https://platform.openai.com/api-keys")
            print("   - Replace the current invalid key in .env")
        else:
            print("2. Get an OpenAI API key from: https://platform.openai.com/api-keys")
            print("   - Add to .env as: OPENAI_API_KEY=sk-...")

    elif openrouter_works and not openai_works:
        print("\n✓ OpenRouter is working - you can use the system!")
        print("\n⚠ OpenAI key is invalid but this is OK if:")
        print("  - You don't need STT/Whisper (Speech-to-Text)")
        print("  - You're OK with no fallback if OpenRouter goes down")
        print("\nTo fix OpenAI key (optional):")
        print("  - Generate new key at: https://platform.openai.com/api-keys")
        print("  - Update .env file")

    elif not openrouter_works and openai_works:
        print("\n⚠ OpenAI is working but OpenRouter is not")
        print("\nTo fix OpenRouter:")
        print("  - Verify key at: https://openrouter.ai/keys")
        print("  - Check account credits")
        print("  - Test model availability")
        print("\nTemporary workaround:")
        print("  - System can use OpenAI as fallback")
        print("  - But OpenRouter is preferred for cost/flexibility")

    else:
        print("\n✓✓ Both API keys are working!")
        print("\nYour system is fully operational with:")
        print("  - OpenRouter as primary provider")
        print("  - OpenAI as fallback")
        print("  - Both LLM and STT services should work")


if __name__ == "__main__":
    asyncio.run(main())
