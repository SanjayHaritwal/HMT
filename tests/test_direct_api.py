"""
Direct API test to see raw gpt-5-mini response structure.

CRITICAL: gpt-5-mini is a REASONING MODEL (like o1-preview/o1-mini)
- Uses hidden reasoning tokens for internal "thinking"
- Reasoning tokens shown in completion_tokens_details.reasoning_tokens
- After reasoning, uses remaining tokens for actual output
- With only 20-100 tokens: ALL consumed by reasoning → NO OUTPUT
- Solution: Use 2000-5000 tokens to allow room for both reasoning and output
"""
import asyncio
import os
import json
import aiohttp

async def test_direct_api():
    """Make direct API call to see exact response structure."""
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        print("❌ No API key found in OPENAI_API_KEY environment variable")
        return

    print(f"✓ Using API key: {api_key[:20]}...")

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    # Payload for gpt-5-mini (reasoning model - needs 2000+ tokens)
    payload = {
        "model": "gpt-5-mini",
        "messages": [
            {"role": "user", "content": "Say hello"}
        ],
        "max_completion_tokens": 3000  # INCREASED from 20 for reasoning model
        # NOTE: Not including temperature - gpt-5-mini uses default=1.0
    }

    print("=" * 80)
    print("DIRECT API TEST - gpt-5-mini (REASONING MODEL)")
    print("=" * 80)
    print(f"\n⚠️  CRITICAL: gpt-5-mini is a REASONING MODEL")
    print(f"   - Uses hidden reasoning tokens (completion_tokens_details.reasoning_tokens)")
    print(f"   - Needs 2000+ tokens: ~1500 for reasoning + ~500+ for output")
    print(f"   - With only 20-100 tokens, ALL consumed by reasoning → NO OUTPUT")
    print(f"\nRequest Payload:")
    print(json.dumps(payload, indent=2))
    print(f"\nMaking API call to: {url}")
    print("Please wait...")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers) as response:
                status = response.status
                text = await response.text()

                print(f"\n{'='*80}")
                print(f"RESPONSE STATUS: {status}")
                print(f"{'='*80}")
                print(f"Response length: {len(text)} bytes")
                print(f"Content-Type: {response.headers.get('Content-Type', 'unknown')}")

                if status == 200:
                    try:
                        data = json.loads(text)
                        print(f"\n{'='*80}")
                        print(f"📋 FULL RESPONSE STRUCTURE")
                        print(f"{'='*80}")
                        print(json.dumps(data, indent=2))

                        print(f"\n{'='*80}")
                        print(f"🔍 DETAILED ANALYSIS")
                        print(f"{'='*80}")
                        print(f"Top-level keys: {list(data.keys())}")

                        if "choices" in data:
                            print(f"\n✓ Found 'choices' array with {len(data['choices'])} item(s)")
                            choice = data["choices"][0]
                            print(f"  Choice keys: {list(choice.keys())}")
                            print(f"  Index: {choice.get('index')}")
                            print(f"  Finish reason: {choice.get('finish_reason')}")

                            message = choice.get("message", {})
                            print(f"\n  Message object keys: {list(message.keys())}")
                            print(f"  Role: {message.get('role')}")

                            # Check ALL fields for content
                            print(f"\n  Checking all message fields for content:")
                            for key in message.keys():
                                value = message[key]
                                if value is not None:
                                    value_type = type(value).__name__
                                    if isinstance(value, str):
                                        preview = value[:100] if len(value) > 100 else value
                                        print(f"    - {key} ({value_type}): '{preview}'")
                                    elif isinstance(value, (list, dict)):
                                        print(f"    - {key} ({value_type}): {len(value)} items")
                                    else:
                                        print(f"    - {key} ({value_type}): {value}")

                            # Specifically check expected content fields
                            content_fields = ['content', 'text', 'reasoning', 'reasoning_content', 'reasoning_details', 'refusal']
                            print(f"\n  Expected content fields:")
                            for field in content_fields:
                                value = message.get(field)
                                if value:
                                    if isinstance(value, str):
                                        print(f"    ✓ {field}: '{value[:100]}'")
                                    else:
                                        print(f"    ✓ {field}: {value}")
                                else:
                                    print(f"    ✗ {field}: None/Empty")

                        # Check usage
                        if "usage" in data:
                            usage = data["usage"]
                            print(f"\n✓ Token Usage:")
                            print(f"  Prompt tokens: {usage.get('prompt_tokens', 0)}")
                            print(f"  Completion tokens: {usage.get('completion_tokens', 0)}")
                            print(f"  Total tokens: {usage.get('total_tokens', 0)}")

                        print(f"\n{'='*80}")
                        print(f"✅ SUCCESS - Response received and parsed")
                        print(f"{'='*80}")

                    except json.JSONDecodeError as e:
                        print(f"\n❌ JSON Parse Error: {e}")
                        print(f"\nRaw response text (first 1000 chars):")
                        print(text[:1000])

                elif status == 400:
                    print(f"\n❌ Bad Request (400)")
                    try:
                        error_data = json.loads(text)
                        print(json.dumps(error_data, indent=2))
                        error_msg = error_data.get("error", {}).get("message", text)
                        print(f"\nError: {error_msg}")
                    except:
                        print(text)

                elif status == 401:
                    print(f"\n❌ Authentication Error (401)")
                    try:
                        error_data = json.loads(text)
                        print(json.dumps(error_data, indent=2))
                    except:
                        print(text)
                    print(f"\n💡 TIP: Check your API key at https://platform.openai.com/api-keys")

                else:
                    print(f"\n❌ API Error ({status})")
                    print(text[:1000])

    except Exception as e:
        print(f"\n❌ Exception occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("\n" + "="*80)
    print("GPT-5-MINI RESPONSE STRUCTURE INSPECTOR")
    print("="*80 + "\n")
    asyncio.run(test_direct_api())
