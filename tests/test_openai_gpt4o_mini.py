#!/usr/bin/env python3
"""
Verify OpenAI API key and test GPT-5-mini availability.

This script focuses on testing the current API key with GPT-5-mini
to determine if the system can proceed with testing.
"""

import os
import sys
import asyncio
import json
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
import aiohttp

# Load environment
env_path = project_root / '.env'
load_dotenv(env_path)


def print_header(title: str):
    """Print section header."""
    print(f"\n{'=' * 80}")
    print(f"  {title}")
    print('=' * 80)


async def test_api_key(api_key):
    """Test if the OpenAI API key is valid."""
    print_header("Step 1: API Key Validation")

    if not api_key:
        print("❌ OPENAI_API_KEY not found in environment")
        return False

    print(f"API Key found: {api_key[:20]}...{api_key[-4:]}")
    print(f"Key type: {'Project-scoped' if api_key.startswith('sk-proj-') else 'Standard'}")

    # Test with models endpoint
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
                    print("✅ API key is valid")
                    return True
                else:
                    error_text = await response.text()
                    print(f"❌ API key validation failed (status {response.status})")
                    print(f"   Error: {error_text[:200]}")
                    return False
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False


async def list_available_models(api_key):
    """List all models available to this API key."""
    print_header("Step 2: Available Models")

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
                    model_ids = sorted([m['id'] for m in models])

                    # Filter for GPT models
                    gpt_models = [m for m in model_ids if 'gpt' in m.lower()]

                    print(f"\n✅ Found {len(gpt_models)} GPT models accessible to your API key:\n")

                    # Group by model family
                    gpt5_models = [m for m in gpt_models if 'gpt-5' in m]
                    gpt4_models = [m for m in gpt_models if 'gpt-4' in m]
                    gpt3_models = [m for m in gpt_models if 'gpt-3' in m]

                    if gpt5_models:
                        print("📦 GPT-5 Models:")
                        for m in gpt5_models:
                            print(f"  {'👉' if 'nano' in m else '  '} {m}")

                    if gpt4_models:
                        print("\n📦 GPT-4 Models:")
                        for m in gpt4_models:
                            marker = '👉' if 'gpt-5-mini' in m else '  '
                            print(f"  {marker} {m}")

                    if gpt3_models:
                        print("\n📦 GPT-3.5 Models:")
                        for m in gpt3_models:
                            print(f"    {m}")

                    return gpt_models
                else:
                    error_text = await response.text()
                    print(f"❌ Failed to list models (status {response.status})")
                    print(f"   Error: {error_text[:200]}")
                    return []

    except Exception as e:
        print(f"❌ Failed to list models: {e}")
        return []


def check_specific_models(models):
    """Check for specific models we care about."""
    print_header("Step 3: Target Model Availability")

    targets = {
        'gpt-5-nano': 'Primary target (cheapest)',
        'gpt-5-mini': 'Fallback (cost-effective)',

    }

    available = {}

    for model, description in targets.items():
        is_available = model in models
        status = '✅' if is_available else '❌'
        print(f"{status} {model:20s} - {description}")
        available[model] = is_available

    return available


async def test_completion(api_key, model: str):
    """Test a simple completion with the specified model."""
    print(f"\n🧪 Testing completion with {model}...")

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

                    print(f"  ✅ Success!")
                    print(f"  Response: {content}")
                    print(f"  Tokens: prompt={usage.get('prompt_tokens', 0)}, "
                          f"completion={usage.get('completion_tokens', 0)}, "
                          f"total={usage.get('total_tokens', 0)}")
                    return True
                else:
                    print(f"  ❌ Failed (status {response.status})")
                    print(f"  Error: {response_text[:200]}")
                    return False

    except Exception as e:
        print(f"  ❌ Failed: {e}")
        return False


def show_pricing():
    """Display pricing information."""
    print_header("Pricing Information")

    print("\n💰 Cost per 1M tokens (Input / Output):")
    print("  gpt-5-nano:     $0.05 / $0.40   (if available)")
    print("  gpt-5-mini:    $0.15 / $0.60   ⭐ Recommended")



async def main():
    """Run the verification."""
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║              OpenAI API Key & GPT-5-mini Verification Test                ║
╚════════════════════════════════════════════════════════════════════════════╝
""")

    api_key = os.getenv("OPENAI_API_KEY")

    # Step 1: Test API key
    is_valid = await test_api_key(api_key)
    if not is_valid:
        print("\n❌ CRITICAL: Cannot proceed without valid API key")
        print("\n📝 Action required:")
        print("   1. Visit: https://platform.openai.com/api-keys")
        print("   2. Generate a new API key")
        print("   3. Update line 200 in .env file")
        print("   4. Re-run this script")
        sys.exit(1)

    # Step 2: List models
    models = await list_available_models(api_key)
    if not models:
        print("\n❌ CRITICAL: Cannot access any models with this API key")
        print("\n📝 Possible issues:")
        print("   • API key is invalid or expired")
        print("   • Billing not set up on OpenAI account")
        print("   • API key lacks model access permissions")
        sys.exit(1)

    # Step 3: Check specific models
    available = check_specific_models(models)

    # Step 4: Test completions
    print_header("Step 4: Model Completion Tests")

    test_results = {}

    # Test in priority order
    priority_models = [
        'gpt-5-nano',
        'gpt-5-mini'
    ]

    for model in priority_models:
        if available.get(model):
            test_results[model] = await test_completion(api_key, model)

    # Step 5: Show pricing
    show_pricing()

    # Step 6: Recommendations
    print_header("Recommendations")

    if available.get('gpt-5-nano') and test_results.get('gpt-5-nano'):
        print("\n✅ OPTIMAL: Use gpt-5-nano as primary")
        print("   • Current configuration is correct")
        print("   • Proceed with testing")
        recommended_model = 'gpt-5-nano'
        fallback_model = 'gpt-5-mini' if available.get('gpt-5-mini') else 'gpt-5-mini'


    elif available.get('gpt-5-mini') and test_results.get('gpt-5-mini'):
        print("\n⚠️  Only gpt-5-mini available")
        print("   • Contact OpenAI support for GPT-5 access")
        recommended_model = 'gpt-5-mini'
        fallback_model = None

    else:
        print("\n❌ CRITICAL: No working GPT models found")
        print("   • Check OpenAI billing and account status")
        print("   • Contact OpenAI support")
        sys.exit(1)

    # Configuration update instructions
    print_header("Next Steps")

    print(f"\n📝 Recommended configuration:")
    print(f"   Primary model:  {recommended_model}")
    if fallback_model:
        print(f"   Fallback model: {fallback_model}")

    if recommended_model != 'gpt-5-nano':
        print(f"\n🔧 Update required in backend/core/agents/llm_agent.py:")
        print(f'   Line 76: model = self.config.get("model", "{recommended_model}")')
        print(f'   Line 77: fallback_model = self.config.get("fallback_model", "{fallback_model}")')

        print(f"\n🔧 Update required in backend/services/llm/client.py:")
        print(f'   Line 97: model: str = ModelName.{recommended_model.upper().replace("-", "_").replace(".", "_")}')

        print("\n   Run after update:")
        print("   python tests/test_all_agents_comprehensive.py")
    else:
        print("\n✅ Configuration already correct!")
        print("\n   Run comprehensive tests:")
        print("   python tests/test_all_agents_comprehensive.py")

    print("\n" + "=" * 80)
    print(f"✅ Verification complete - Recommended model: {recommended_model}")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
