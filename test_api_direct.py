#!/usr/bin/env python3
"""Direct API key and model testing."""

import os
import asyncio
from openai import OpenAI

api_key = os.getenv("OPENAI_API_KEY")
print(f"🔑 API Key: {api_key[:20]}...{api_key[-4:]}")
print(f"🔑 API Key length: {len(api_key)}")

client = OpenAI(api_key=api_key)

# Test 1: Try to list models
print("\n" + "="*80)
print("TEST 1: List available models")
print("="*80)
try:
    models = client.models.list()
    model_ids = sorted([m.id for m in models.data if 'gpt' in m.id.lower()])
    print(f"✅ Successfully listed {len(model_ids)} GPT models:")
    for model in model_ids[:10]:
        print(f"  - {model}")
    if len(model_ids) > 10:
        print(f"  ... and {len(model_ids) - 10} more")

    # Check if gpt-5-mini exists
    if 'gpt-5-mini' in model_ids:
        print("\n✅ gpt-5-mini IS AVAILABLE!")
    else:
        print("\n❌ gpt-5-mini NOT in available models")
        print("Available GPT-5 models:", [m for m in model_ids if 'gpt-5' in m])
        print("Available GPT-4 models:", [m for m in model_ids if 'gpt-4' in m])

except Exception as e:
    print(f"❌ Failed to list models: {e}")

# Test 2: Try a simple chat completion with gpt-3.5-turbo (should always work)
print("\n" + "="*80)
print("TEST 2: Chat completion with gpt-3.5-turbo (baseline test)")
print("="*80)
try:
    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Say 'OK'"}],
        max_tokens=5
    )
    print(f"✅ gpt-3.5-turbo works: {response.choices[0].message.content}")
except Exception as e:
    print(f"❌ gpt-3.5-turbo failed: {e}")
    print("⚠️  This means your API key has fundamental issues!")

# Test 3: Try with gpt-4o-mini (newer model)
print("\n" + "="*80)
print("TEST 3: Chat completion with gpt-4o-mini")
print("="*80)
try:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "Say 'OK'"}],
        max_completion_tokens=5
    )
    print(f"✅ gpt-4o-mini works: {response.choices[0].message.content}")
except Exception as e:
    print(f"❌ gpt-4o-mini failed: {e}")

# Test 4: Try with gpt-5-mini
print("\n" + "="*80)
print("TEST 4: Chat completion with gpt-5-mini")
print("="*80)
try:
    response = client.chat.completions.create(
        model="gpt-5-mini",
        messages=[{"role": "user", "content": "Say 'OK'"}],
        max_completion_tokens=5
    )
    print(f"✅ gpt-5-mini works: {response.choices[0].message.content}")
except Exception as e:
    print(f"❌ gpt-5-mini failed: {e}")
    error_str = str(e)
    if "404" in error_str:
        print("⚠️  Model not found (404) - gpt-5-mini may not exist or you don't have access")
    elif "401" in error_str or "403" in error_str:
        print("⚠️  Authentication error - check your API key permissions")

# Test 5: Check environment variables
print("\n" + "="*80)
print("TEST 5: Environment variables")
print("="*80)
print(f"OPENAI_API_KEY: {'Set' if os.getenv('OPENAI_API_KEY') else 'Not set'}")
print(f"OPENAI_ORG: {os.getenv('OPENAI_ORG', 'Not set')}")
print(f"OPENAI_PROJECT: {os.getenv('OPENAI_PROJECT', 'Not set')}")
print(f"OPENAI_BASE_URL: {os.getenv('OPENAI_BASE_URL', 'Not set')}")

#openrouter api key