#!/usr/bin/env python3
"""
Test OpenAI API key validity and GPT-5 nano model availability.

This script verifies:
1. API key is valid and active
2. API key has access to gpt-5-nano model
3. Fallback to gpt-5-mini works if needed
4. Lists all available models for the API key
"""

import os
import sys
import asyncio
import json
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import aiohttp
from dotenv import load_dotenv

# Load environment variables
env_path = project_root / '.env'
if env_path.exists():
    load_dotenv(env_path)
    print(f"✅ Loaded environment from {env_path}")
else:
    print(f"⚠️  No .env file found at {env_path}")


def print_section(title: str):
    """Print a section header."""
    print(f"\n{'=' * 80}")
    print(f"  {title}")
    print('=' * 80)


async def test_api_key_validity(api_key: str) -> bool:
    """Test if API key is valid by making a simple request."""
    print_section("TEST 1: API Key Validity")

    if not api_key:
        print("❌ OPENAI_API_KEY not found in environment")
        return False

    print(f"API Key: {api_key[:15]}...{api_key[-4:]}")

    url = "https://api.openai.com/v1/models"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    print("✅ API key is VALID")
                    data = await response.json()
                    models = data.get('data', [])
                    print(f"✅ API key has access to {len(models)} models")
                    return True
                elif response.status == 401:
                    error_text = await response.text()
                    print(f"❌ API key is INVALID (401 Unauthorized)")
                    print(f"Error: {error_text}")
                    return False
                else:
                    error_text = await response.text()
                    print(f"⚠️  Unexpected status code: {response.status}")
                    print(f"Error: {error_text}")
                    return False
    except Exception as e:
        print(f"❌ Failed to connect to OpenAI API: {e}")
        return False


async def list_available_models(api_key: str) -> list:
    """List all models accessible with this API key."""
    print_section("TEST 2: Available Models")

    url = "https://api.openai.com/v1/models"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    models = data.get('data', [])

                    # Filter for GPT models
                    gpt_models = [m['id'] for m in models if 'gpt' in m['id'].lower()]
                    gpt_models.sort()

                    print(f"\n✅ Found {len(gpt_models)} GPT models:")
                    for model in gpt_models:
                        marker = "👉" if 'gpt-5-nano' in model or 'gpt-5-mini' in model else "  "
                        print(f"{marker} {model}")

                    return gpt_models
                else:
                    print(f"❌ Failed to list models (status {response.status})")
                    return []
    except Exception as e:
        print(f"❌ Failed to list models: {e}")
        return []


async def test_model_completion(api_key: str, model: str) -> bool:
    """Test if a specific model works with a simple completion."""
    print(f"\nTesting model: {model}")

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'OK' if you can read this."}
        ],
        "max_tokens": 10,
        "temperature": 0.3
    }

    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload, headers=headers) as response:
                response_text = await response.text()

                if response.status == 200:
                    data = json.loads(response_text)
                    content = data['choices'][0]['message']['content']
                    usage = data.get('usage', {})

                    print(f"  ✅ {model} works!")
                    print(f"  Response: {content}")
                    print(f"  Tokens - Prompt: {usage.get('prompt_tokens', 0)}, "
                          f"Completion: {usage.get('completion_tokens', 0)}, "
                          f"Total: {usage.get('total_tokens', 0)}")
                    return True
                elif response.status == 404:
                    print(f"  ❌ {model} NOT FOUND (404) - Model not available")
                    return False
                elif response.status == 401:
                    print(f"  ❌ {model} UNAUTHORIZED (401) - API key issue")
                    return False
                else:
                    print(f"  ⚠️  {model} failed with status {response.status}")
                    print(f"  Response: {response_text[:200]}")
                    return False
    except asyncio.TimeoutError:
        print(f"  ❌ {model} request timed out")
        return False
    except Exception as e:
        print(f"  ❌ {model} failed: {e}")
        return False


async def main():
    """Run all verification tests."""
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                  OpenAI API Key & GPT-5 Nano Verification                  ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)

    # Get API key
    api_key = os.getenv("OPENAI_API_KEY")

    # Test 1: API Key Validity
    if not await test_api_key_validity(api_key):
        print("\n❌ FAILED: API key is invalid. Please update .env with valid OPENAI_API_KEY")
        print("\nGenerate a new key at: https://platform.openai.com/api-keys")
        sys.exit(1)

    # Test 2: List Available Models
    models = await list_available_models(api_key)

    # Test 3: Check GPT-5 nano availability
    print_section("TEST 3: GPT-5 Nano Availability")

    has_gpt5_nano = any('gpt-5-nano' in m for m in models)
    has_gpt4o_mini = any('gpt-5-mini' in m for m in models)

    if has_gpt5_nano:
        print("✅ gpt-5-nano found in available models")
    else:
        print("❌ gpt-5-nano NOT found in available models")
        print("   (Model may not be publicly available yet)")

    if has_gpt4o_mini:
        print("✅ gpt-5-mini found in available models (fallback)")
    else:
        print("⚠️  gpt-5-mini NOT found (unexpected)")

    # Test 4: Test actual model completions
    print_section("TEST 4: Model Completion Tests")

    models_to_test = []
    if has_gpt5_nano:
        models_to_test.append("gpt-5-nano")
    if has_gpt4o_mini:
        models_to_test.append("gpt-5-mini")

    results = {}
    for model in models_to_test[:5]:  # Test max 5 models
        results[model] = await test_model_completion(api_key, model)

    # Final Summary
    print_section("SUMMARY & RECOMMENDATIONS")

    print("\n📊 Test Results:")
    print(f"  • API Key Valid: ✅")
    print(f"  • Models Available: {len(models)}")
    print(f"  • GPT-5 nano accessible: {'✅' if has_gpt5_nano else '❌'}")
    print(f"  • GPT-5 mini accessible: {'✅' if has_gpt4o_mini else '❌'}")

    print("\n💡 Recommendations:")

    if has_gpt5_nano and results.get("gpt-5-nano"):
        print("  ✅ PROCEED with gpt-5-nano as primary model")
        print("  ✅ Use gpt-5-mini as fallback")
        print("  ✅ Current configuration is optimal!")
    elif has_gpt4o_mini and results.get("gpt-5-mini"):
        print("  ⚠️  gpt-5-nano not available, use gpt-5-mini as primary")
        print("  📝 Update configuration:")
        print("     - Set primary model to 'gpt-5-mini'")
        print("     - Keep 'gpt-5-nano' as future upgrade target")
        print("  💰 gpt-5-mini is still cost-effective")
    else:
        print("  ❌ Neither gpt-5-nano nor gpt-5-mini available")
        print("  📝 Check API key tier and billing")

    # Cost information
    print("\n💰 Cost Information (per 1M tokens):")
    print("  gpt-5-nano:     $0.05 input / $0.40 output (if available)")
    print("  gpt-5-mini:    $0.15 input / $0.60 output")


    # Next steps
    print("\n🚀 Next Steps:")
    if has_gpt5_nano and results.get("gpt-5-nano"):
        print("  1. ✅ Configuration is correct")
        print("  2. Run comprehensive agent tests:")
        print("     python tests/test_all_agents_comprehensive.py")
    elif has_gpt4o_mini and results.get("gpt-5-mini"):
        print("  1. Update backend/core/agents/llm_agent.py:")
        print("     Change default model to 'gpt-5-mini'")
        print("  2. Run comprehensive agent tests:")
        print("     python tests/test_all_agents_comprehensive.py")
    else:
        print("  1. Check OpenAI billing and API tier")
        print("  2. Verify API key has sufficient credits")
        print("  3. Contact OpenAI support for model access")

    print("\n" + "=" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
