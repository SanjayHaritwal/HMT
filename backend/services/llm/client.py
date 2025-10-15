

"""
LLM Client Service with OpenAI primary and OpenRouter fallback.

This module provides an async client for LLM API calls with dual-provider support:
- PRIMARY: OpenAI API with model "gpt-4o-mini"
- FALLBACK: OpenRouter API with model "openai/gpt-4o-mini"
Includes retry logic, error handling, structured JSON mode, and automatic failover.
"""

import os
import logging
import json
import asyncio
from typing import Optional, Dict, Any, List
from enum import Enum
from pathlib import Path
import aiohttp

# Load .env file if present
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent.parent.parent / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        logging.debug(f"Loaded environment from {env_path}")
except ImportError:
    pass

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)

logger = logging.getLogger(__name__)


class ModelName(str, Enum):
    """Supported model names."""
    OPENAI_GPT5_MINI = "gpt-5-mini"           # Primary OpenAI model - temperature must be 1.0 (default)
    OPENROUTER_GPT5_MINI = "openai/gpt-5-mini"  # Fallback model on OpenRouter


class LLMClientError(Exception):
    pass


class LLMAPIError(LLMClientError):
    pass


class LLMTimeoutError(LLMClientError):
    pass


class LLMRateLimitError(LLMClientError):
    pass


class LLMClient:
    """
    Async client for LLM APIs with OpenAI primary and OpenRouter fallback.
    """

    def __init__(
        self,
        model: str = ModelName.OPENAI_GPT5_MINI,
        temperature=1.0,  # gpt-5-mini only supports temperature=1.0 (default)
        max_tokens: int = 16000,  # PRODUCTION: Optimal for reasoning models (12K reasoning + 4K output)
        timeout: int = 900,  # PRODUCTION: 15min for long-running reasoning operations
        openai_api_key: Optional[str] = None,
        openrouter_api_key: Optional[str] = None,
        fallback_model: str = ModelName.OPENROUTER_GPT5_MINI
    ):
        self.model = model
        self.fallback_model = fallback_model
        self.temperature = max(0.0, min(2.0, temperature))
        self.max_tokens = max_tokens
        self.timeout = timeout

        # Load API keys
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        self.openrouter_api_key = openrouter_api_key or os.getenv("OPENROUTER_API_KEY")

        if not self.openai_api_key and not self.openrouter_api_key:
            raise ValueError(
                "At least one API key must be provided:\n"
                "- OPENAI_API_KEY (primary)\n"
                "- OPENROUTER_API_KEY (fallback)"
            )

        # API endpoints
        self.openai_url = "https://api.openai.com/v1/chat/completions"
        self.openrouter_url = "https://openrouter.ai/api/v1/chat/completions"

        # Provider priority
        self.primary_provider = "openai" if self.openai_api_key else "openrouter"
        self.has_fallback = bool(self.openai_api_key and self.openrouter_api_key)

        logger.info(
            f"Initialized LLM client:\n"
            f"  Primary: {self.primary_provider} with model={model}\n"
            f"  Fallback: {'yes' if self.has_fallback else 'no'}\n"
            f"  Temperature: {temperature}, Max tokens: {max_tokens}\n"
            f"  Timeout: {timeout}s"
        )

    def _get_model_config(self, model_name: str) -> Dict[str, Any]:
        """
        Get model-specific configuration.

        Different models have different capabilities:
        - Some support custom temperature (gpt-5-mini does NOT)
        - Some support structured output (response_format)
        - Some have different parameter requirements
        """
        configs = {
            "gpt-5-mini": {
                "supports_custom_temperature": False,  # CRITICAL: Only default=1.0 supported
                "default_temperature": 1.0,
                "supports_response_format": True,
                "supports_json_mode": True,
                "requires_beta_header": False,
                "is_reasoning_model": True,  # Uses hidden reasoning tokens
                "max_tokens_limit": 16000,  # PRODUCTION: Optimal limit for reasoning models
            },
            "gpt-4o-mini": {
                "supports_custom_temperature": True,
                "default_temperature": 0.7,
                "supports_response_format": True,
                "supports_json_mode": True,
                "requires_beta_header": False,
                "is_reasoning_model": False,
                "max_tokens_limit": 16000,
            },
            "gpt-4o": {
                "supports_custom_temperature": True,
                "default_temperature": 0.7,
                "supports_response_format": True,
                "supports_json_mode": True,
                "requires_beta_header": False,
                "is_reasoning_model": False,
                "max_tokens_limit": 16000,
            },
            "gpt-4-turbo": {
                "supports_custom_temperature": True,
                "default_temperature": 0.7,
                "supports_response_format": True,
                "supports_json_mode": True,
                "requires_beta_header": False,
                "is_reasoning_model": False,
                "max_tokens_limit": 16000,
            },
            "gpt-3.5-turbo": {
                "supports_custom_temperature": True,
                "default_temperature": 0.7,
                "supports_response_format": True,
                "supports_json_mode": True,
                "requires_beta_header": False,
                "is_reasoning_model": False,
                "max_tokens_limit": 16000,
            },
        }

        # Default configuration for unknown models
        return configs.get(model_name, {
            "supports_custom_temperature": True,
            "default_temperature": 0.7,
            "supports_response_format": True,
            "supports_json_mode": True,
            "requires_beta_header": False,
            "is_reasoning_model": False,
            "max_tokens_limit": 16000,
        })

    @retry(
        stop=stop_after_attempt(2),  # PRODUCTION: 2 attempts (saves time on permanent failures)
        wait=wait_exponential(multiplier=1, min=4, max=20),  # PRODUCTION: Longer waits for reasoning models
        retry=retry_if_exception_type((LLMAPIError, LLMRateLimitError, aiohttp.ClientError)),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )
    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: Optional[Dict[str, Any]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Get completion from LLM API with model-specific parameter handling.

        For gpt-5-mini: temperature parameter is omitted (uses default=1.0)
        For other models: temperature can be customized
        """
        # Handle temperature based on model capabilities
        model_config = self._get_model_config(self.model)

        if temperature is None:
            # User didn't specify - check if model supports custom temperature
            if model_config.get("supports_custom_temperature", True):
                temp = self.temperature
            else:
                # Model doesn't support custom temperature (like gpt-5-mini)
                temp = None  # Don't send temperature parameter
        elif not model_config.get("supports_custom_temperature", True):
            # User specified temperature but model doesn't support it
            logger.warning(
                f"{self.model} doesn't support custom temperature. "
                f"Ignoring requested temperature={temperature}, using default=1.0"
            )
            temp = None
        else:
            temp = temperature

        max_tok = max_tokens if max_tokens is not None else self.max_tokens

        # PRODUCTION: No minimum token enforcement - allow full flexibility for variable-length reasoning
        # Reasoning models (gpt-5-mini) use variable reasoning tokens based on complexity
        # Default 16K tokens is optimal, but allow users to override for any use case

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # Try OpenAI first (primary)
        if self.openai_api_key:
            try:
                logger.debug(f"Trying OpenAI primary with model={self.model}")
                return await self._call_openai(messages, response_format, temp, max_tok)
            except Exception as e:
                logger.warning(f"OpenAI primary failed: {e}")
                if not self.has_fallback:
                    raise

        # Fallback: OpenRouter
        if self.openrouter_api_key:
            try:
                logger.debug(f"Trying OpenRouter fallback with model={self.fallback_model}")
                return await self._call_openrouter(messages, response_format, temp, max_tok)
            except Exception as e:
                logger.error(f"OpenRouter fallback also failed: {e}")
                raise

        raise LLMClientError("No API providers available")

    async def _call_openai(
        self,
        messages: List[Dict],
        response_format: Optional[Dict],
        temperature: Optional[float],  # Now Optional - None means don't send parameter
        max_tokens: int
    ) -> str:
        """
        Call OpenAI API with model-specific parameter handling.

        For gpt-5-mini: temperature is omitted (uses model default=1.0)
        For other models: temperature can be customized
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "max_completion_tokens": max_tokens
        }

        # Only add temperature if provided (gpt-5-mini requires omission)
        if temperature is not None:
            payload["temperature"] = temperature
        else:
            logger.debug(f"{self.model} using default temperature (omitting parameter)")

        # Add response_format if provided
        if response_format:
            payload["response_format"] = response_format

        headers = {
            "Authorization": f"Bearer {self.openai_api_key}",
            "Content-Type": "application/json"
        }

        return await self._make_api_call(self.openai_url, payload, headers, "OpenAI")

    async def _call_openrouter(
        self,
        messages: List[Dict],
        response_format: Optional[Dict],
        temperature: Optional[float],  # Now Optional - None means don't send parameter
        max_tokens: int
    ) -> str:
        """
        Call OpenRouter API (fallback) with model-specific parameter handling.
        """
        payload = {
            "model": self.fallback_model,
            "messages": messages,
            "max_completion_tokens": max_tokens
        }

        # Only add temperature if provided
        if temperature is not None:
            payload["temperature"] = temperature
        else:
            logger.debug(f"{self.fallback_model} using default temperature (omitting parameter)")

        # OpenRouter does NOT support response_format reliably — omit for safety
        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/ahp-humility",
            "X-Title": "AHP Humility Scoring System"
        }

        return await self._make_api_call(self.openrouter_url, payload, headers, "OpenRouter")

    async def _make_api_call(self, url: str, payload: Dict, headers: Dict, provider_name: str) -> str:
        """
        Make API call with proper async timeout handling.

        Args:
            url: API endpoint
            payload: Request payload
            headers: Request headers
            provider_name: Provider name for logging

        Returns:
            Response content string

        Raises:
            LLMAPIError, LLMRateLimitError, asyncio.TimeoutError
        """
        # SIMPLIFIED: Just use total timeout, no complex configuration
        timeout = aiohttp.ClientTimeout(total=self.timeout)

        # Request logging
        logger.debug(f"{provider_name} API REQUEST:")
        logger.debug(f"  URL: {url}")
        logger.debug(f"  Model: {payload.get('model')}")
        logger.debug(f"  Max tokens: {payload.get('max_completion_tokens', payload.get('max_tokens'))}")
        logger.debug(f"  Timeout: {self.timeout}s")

        # Create new session for each request (aiohttp handles connection pooling internally)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload, headers=headers) as response:
                response_text = await response.text()

                # Response logging
                logger.debug(f"{provider_name} Response:")
                logger.debug(f"  Status: {response.status}")
                logger.debug(f"  Content-Type: {response.headers.get('Content-Type', 'unknown')}")
                logger.debug(f"  Response length: {len(response_text)} bytes")

                if response.status == 200:
                    return await self._parse_success_response(response_text, provider_name)

                elif response.status == 400:
                    # Parse error for better debugging
                    try:
                        error_data = json.loads(response_text)
                        error_msg = error_data.get("error", {}).get("message", response_text)
                        error_code = error_data.get("error", {}).get("code", "unknown")

                        logger.error(f"{provider_name} 400 Bad Request:")
                        logger.error(f"  Message: {error_msg}")
                        logger.error(f"  Code: {error_code}")
                        logger.error(f"  Model: {payload.get('model')}")

                        raise LLMAPIError(
                            f"{provider_name} Invalid Parameter: {error_msg}"
                        )
                    except json.JSONDecodeError:
                        raise LLMAPIError(f"{provider_name} API error (400): {response_text}")

                elif response.status == 401:
                    raise LLMAPIError(f"{provider_name} Authentication failed. Check API key.")

                elif response.status == 429:
                    raise LLMRateLimitError(f"{provider_name} rate limit exceeded: {response_text}")

                elif response.status >= 500:
                    raise LLMAPIError(f"{provider_name} server error ({response.status}): {response_text}")

                else:
                    raise LLMAPIError(f"{provider_name} API error ({response.status}): {response_text}")

    async def _parse_success_response(self, response_text: str, provider_name: str) -> str:
        """
        Parse successful API response with comprehensive debugging for gpt-5-mini.

        Handles multiple response structures:
        - Standard content field
        - Reasoning model responses
        - Alternative text fields
        - Refusal detection
        """
        try:
            response_json = json.loads(response_text)

            # LOG FULL RESPONSE STRUCTURE FOR DEBUGGING
            logger.debug(f"{provider_name} Full Response Structure:")
            logger.debug(f"  Response keys: {list(response_json.keys())}")

            choices = response_json.get("choices", [])
            if not choices:
                logger.error(f"{provider_name} response has no choices")
                logger.error(f"Full response: {json.dumps(response_json, indent=2)[:1000]}")
                raise LLMClientError(f"No choices in {provider_name} response")

            choice = choices[0]
            logger.debug(f"  Choice keys: {list(choice.keys())}")

            # Check finish_reason
            finish_reason = choice.get("finish_reason", "unknown")
            logger.debug(f"  Finish reason: {finish_reason}")

            message = choice.get("message", {})
            logger.debug(f"  Message keys: {list(message.keys())}")

            # Check for refusal first (gpt-5-mini might refuse certain requests)
            refusal = message.get("refusal")
            if refusal:
                logger.warning(f"{provider_name} refused request: {refusal}")
                raise LLMClientError(f"{provider_name} refused: {refusal}")

            # Strategy 1: Standard content field
            content = message.get("content", "")
            if content and content.strip():
                logger.debug(f"  ✓ Got content from 'content' field ({len(content)} chars)")
                return content.strip()

            # Strategy 2: Check for text field (some models use this)
            text = message.get("text", "")
            if text and text.strip():
                logger.debug(f"  ✓ Got content from 'text' field ({len(text)} chars)")
                return text.strip()

            # Strategy 3: Reasoning field (for reasoning models)
            reasoning = message.get("reasoning", "")
            if reasoning and reasoning.strip():
                logger.debug(f"  ✓ Got content from 'reasoning' field ({len(reasoning)} chars)")
                return reasoning.strip()

            # Strategy 4: Reasoning content (alternative field)
            reasoning_content = message.get("reasoning_content", "")
            if reasoning_content and reasoning_content.strip():
                logger.debug(f"  ✓ Got content from 'reasoning_content' field ({len(reasoning_content)} chars)")
                return reasoning_content.strip()

            # Strategy 5: Check reasoning_details array
            reasoning_details = message.get("reasoning_details", [])
            if reasoning_details:
                logger.debug(f"  Found reasoning_details array with {len(reasoning_details)} items")
                for detail in reasoning_details:
                    if detail.get("type") == "reasoning.summary":
                        summary = detail.get("summary", "")
                        if summary and summary.strip():
                            logger.debug(f"  ✓ Got content from reasoning.summary ({len(summary)} chars)")
                            return summary.strip()

            # Strategy 6: Check for function_call or tool_calls (shouldn't happen but just in case)
            function_call = message.get("function_call")
            tool_calls = message.get("tool_calls")
            if function_call or tool_calls:
                logger.warning(f"{provider_name} returned function/tool calls instead of text")
                logger.warning(f"  function_call: {function_call}")
                logger.warning(f"  tool_calls: {tool_calls}")
                raise LLMClientError(f"{provider_name} returned function calls, not text content")

            # No content found - log everything for debugging
            logger.error(f"❌ No content found in any field!")
            logger.error(f"Full message object: {json.dumps(message, indent=2)}")
            logger.error(f"Full choice object: {json.dumps(choice, indent=2)[:500]}")
            logger.error(f"Full response (first 1000 chars): {response_text[:1000]}")

            raise LLMClientError(
                f"Empty content in {provider_name} response. "
                f"Finish reason: {finish_reason}. "
                f"Check logs for full response details."
            )

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse {provider_name} JSON response: {e}")
            logger.error(f"Response text (first 500 chars): {response_text[:500]}")
            raise LLMClientError(f"Failed to parse {provider_name} JSON response: {e}")
        except KeyError as e:
            logger.error(f"Missing expected key in {provider_name} response: {e}")
            logger.error(f"Response text (first 500 chars): {response_text[:500]}")
            raise LLMClientError(f"Missing expected key in {provider_name} response: {e}")

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get structured JSON response from the LLM.

        Handles models that don't support response_format by:
        1. Adding JSON instructions to system prompt
        2. Extracting JSON from markdown code blocks
        3. Falling back to raw JSON parsing
        """
        model_config = self._get_model_config(self.model)

        # Add JSON instruction to system prompt if model doesn't support response_format reliably
        if not model_config.get("supports_response_format", True):
            enhanced_system_prompt = (
                f"{system_prompt}\n\n"
                "CRITICAL: You must respond with valid JSON only. "
                "Do not include any text before or after the JSON object."
            )
            response_format = None
        else:
            enhanced_system_prompt = system_prompt
            response_format = {"type": "json_object"}

        response_text = await self.complete(
            system_prompt=enhanced_system_prompt,
            user_prompt=user_prompt,
            response_format=response_format,
            temperature=temperature,
            max_tokens=max_tokens
        )

        try:
            # Try direct JSON parsing first
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                if end > start:
                    json_text = response_text[start:end].strip()
                    try:
                        return json.loads(json_text)
                    except json.JSONDecodeError:
                        pass

            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.find("```", start)
                if end > start:
                    json_text = response_text[start:end].strip()
                    try:
                        return json.loads(json_text)
                    except json.JSONDecodeError:
                        pass

            # If all else fails, log error and raise
            logger.error(f"Invalid JSON response (first 200 chars): {response_text[:200]}")
            raise LLMClientError(
                f"Invalid JSON response from LLM. "
                f"First 500 chars: {response_text[:500]}"
            )

    def __repr__(self) -> str:
        return (
            f"LLMClient(primary={self.primary_provider}, "
            f"model={self.model}, fallback={'yes' if self.has_fallback else 'no'})"
        )
