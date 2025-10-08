#!/usr/bin/env python3
"""
API Key Validation Test
Tests both OpenAI and OpenRouter API keys to verify they're valid and working.
"""

import os
import asyncio
import aiohttp
import json
from typing import Optional, Dict, Any


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


async def test_openai_key(api_key: str) -> Dict[str, Any]:
    """Test OpenAI API key with a minimal completion request."""
    print(f"\n{Colors.BLUE}Testing OpenAI API Key...{Colors.END}")
    print(f"Key (masked): {api_key[:20]}...{api_key[-4:]}")

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "gpt-5-mini",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'API key is valid' if you can read this."}
        ],
        "max_tokens": 20,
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

                    return {
                        'valid': True,
                        'status': response.status,
                        'model': data['model'],
                        'response': content,
                        'tokens_used': usage.get('total_tokens', 0),
                        'error': None
                    }
                else:
                    error_data = json.loads(response_text)
                    return {
                        'valid': False,
                        'status': response.status,
                        'error': error_data.get('error', {}).get('message', response_text)
                    }

    except aiohttp.ClientError as e:
        return {
            'valid': False,
            'error': f"Network error: {str(e)}"
        }
    except Exception as e:
        return {
            'valid': False,
            'error': f"Unexpected error: {str(e)}"
        }


async def test_openrouter_key(api_key: str) -> Dict[str, Any]:
    """Test OpenRouter API key with a minimal completion request."""
    print(f"\n{Colors.BLUE}Testing OpenRouter API Key...{Colors.END}")
    print(f"Key (masked): {api_key[:20]}...{api_key[-4:]}")

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:3000",
        "X-Title": "AHP Humility API Key Test"
    }
    payload = {
        "model": "gpt-5-nano",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'API key is valid' if you can read this."}
        ],
        "max_tokens": 20,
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

                    return {
                        'valid': True,
                        'status': response.status,
                        'model': data.get('model', 'openai/gpt-5-mini'),
                        'response': content,
                        'tokens_used': usage.get('total_tokens', 0),
                        'error': None
                    }
                else:
                    try:
                        error_data = json.loads(response_text)
                        error_msg = error_data.get('error', {})
                        if isinstance(error_msg, dict):
                            error_msg = error_msg.get('message', response_text)
                    except:
                        error_msg = response_text

                    return {
                        'valid': False,
                        'status': response.status,
                        'error': error_msg
                    }

    except aiohttp.ClientError as e:
        return {
            'valid': False,
            'error': f"Network error: {str(e)}"
        }
    except Exception as e:
        return {
            'valid': False,
            'error': f"Unexpected error: {str(e)}"
        }


def print_result(service: str, result: Dict[str, Any]):
    """Print formatted test result."""
    print(f"\n{Colors.BOLD}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{service} API Key Test Result{Colors.END}")
    print(f"{Colors.BOLD}{'='*70}{Colors.END}")

    if result['valid']:
        print(f"{Colors.GREEN}✅ API Key is VALID and WORKING{Colors.END}")
        print(f"\n{Colors.BOLD}Details:{Colors.END}")
        print(f"  • Status Code: {result['status']}")
        print(f"  • Model: {result['model']}")
        print(f"  • Response: {result['response']}")
        print(f"  • Tokens Used: {result['tokens_used']}")
    else:
        print(f"{Colors.RED}❌ API Key is INVALID or NOT WORKING{Colors.END}")
        print(f"\n{Colors.BOLD}Error Details:{Colors.END}")
        if 'status' in result:
            print(f"  • Status Code: {result['status']}")
        print(f"  • Error: {result['error']}")

        # Provide helpful suggestions based on error
        error_str = str(result.get('error', '')).lower()
        print(f"\n{Colors.YELLOW}💡 Troubleshooting Suggestions:{Colors.END}")

        if 'invalid' in error_str or '401' in str(result.get('status', '')):
            print(f"  • The API key appears to be invalid or incorrect")
            print(f"  • Double-check the key in your environment variables")
            print(f"  • Make sure there are no extra spaces or quotes")
            print(f"  • For OpenAI: Get a valid key from https://platform.openai.com/api-keys")
            print(f"  • For OpenRouter: Get a valid key from https://openrouter.ai/keys")
        elif 'quota' in error_str or 'billing' in error_str:
            print(f"  • Your API account may have insufficient credits")
            print(f"  • Check your billing and usage at the provider's dashboard")
        elif 'rate limit' in error_str or '429' in str(result.get('status', '')):
            print(f"  • You've hit the rate limit")
            print(f"  • Wait a moment and try again")
        elif 'network' in error_str:
            print(f"  • Check your internet connection")
            print(f"  • Verify you can access the API endpoint")

    print(f"{Colors.BOLD}{'='*70}{Colors.END}\n")


async def main():
    """Main test function."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}API KEY VALIDATION TEST{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}")

    # Check for API keys in environment
    openai_key = os.getenv('OPENAI_API_KEY')
    openrouter_key = os.getenv('OPENROUTER_API_KEY')

    print(f"\n{Colors.BOLD}Checking Environment Variables:{Colors.END}")
    print(f"  • OPENAI_API_KEY: {'✅ Found' if openai_key else '❌ Not found'}")
    print(f"  • OPENROUTER_API_KEY: {'✅ Found' if openrouter_key else '❌ Not found'}")

    if not openai_key and not openrouter_key:
        print(f"\n{Colors.RED}❌ ERROR: No API keys found in environment!{Colors.END}")
        print(f"\n{Colors.YELLOW}To set API keys, run:{Colors.END}")
        print(f"  export OPENAI_API_KEY='your-openai-api-key-here'")
        print(f"  # OR")
        print(f"  export OPENROUTER_API_KEY='your-openrouter-api-key-here'")
        return

    # Test OpenAI key if present
    if openai_key:
        result = await test_openai_key(openai_key)
        print_result("OpenAI", result)
    else:
        print(f"\n{Colors.YELLOW}⚠️  Skipping OpenAI test (no key found){Colors.END}")

    # Test OpenRouter key if present
    if openrouter_key:
        result = await test_openrouter_key(openrouter_key)
        print_result("OpenRouter", result)
    else:
        print(f"\n{Colors.YELLOW}⚠️  Skipping OpenRouter test (no key found){Colors.END}")

    print(f"\n{Colors.BOLD}Test Complete!{Colors.END}\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Test cancelled by user{Colors.END}\n")
    except Exception as e:
        print(f"\n{Colors.RED}Unexpected error: {e}{Colors.END}\n")
        import traceback
        traceback.print_exc()
