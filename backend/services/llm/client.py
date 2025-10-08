"""
LLM Client Service with OpenRouter primary and OpenAI fallback.

This module provides an async client for LLM API calls with dual-provider support:
- PRIMARY: OpenRouter API with model "openai/gpt-4o-mini"
- FALLBACK: OpenAI API with model "gpt-4o-mini"
Built-in retry logic, error handling, and automatic failover included.
"""

import os
import logging
import json
import asyncio
from typing import Optional, Dict, Any, List
from enum import Enum
from pathlib import Path

import aiohttp

# Load .env file if it exists
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent.parent.parent / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        logging.debug(f"Loaded environment from {env_path}")
except ImportError:
    # dotenv not installed, will use system environment variables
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
    # Primary: OpenRouter format
    OPENROUTER_GPT5_NANO = "openai/gpt-5-nano"  # Reasoning model
    OPENROUTER_GPT4O_MINI = "openai/gpt-4o-mini"
    OPENROUTER_GPT35_TURBO = "openai/gpt-3.5-turbo"

    # Fallback: OpenAI direct format
    OPENAI_GPT5_NANO = "gpt-5-nano"  # Reasoning model
    OPENAI_GPT4O_MINI = "gpt-4o-mini"
    OPENAI_GPT35_TURBO = "gpt-3.5-turbo"


class LLMClientError(Exception):
    """Base exception for LLM client errors."""
    pass


class LLMAPIError(LLMClientError):
    """Exception for API-related errors."""
    pass


class LLMTimeoutError(LLMClientError):
    """Exception for timeout errors."""
    pass


class LLMRateLimitError(LLMClientError):
    """Exception for rate limit errors."""
    pass


class LLMClient:
    """
    Async client for LLM APIs with OpenRouter primary and OpenAI fallback.

    This client handles:
    - PRIMARY: OpenRouter API calls with model "openai/gpt-4o-mini"
    - FALLBACK: OpenAI API calls with model "gpt-4o-mini" (if OpenRouter fails)
    - Automatic retries with exponential backoff
    - Timeout management
    - JSON response parsing
    - Error handling and logging

    Attributes:
        model: Primary model name (openai/gpt-4o-mini for OpenRouter)
        fallback_model: Fallback model (gpt-4o-mini for OpenAI)
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum tokens in response
        timeout: Request timeout in seconds
        openrouter_api_key: OpenRouter API key
        openai_api_key: OpenAI API key (fallback)
        openrouter_url: OpenRouter API endpoint
        openai_url: OpenAI API endpoint
    """

    def __init__(
        self,
        model: str = ModelName.OPENROUTER_GPT4O_MINI,
        temperature=0.3,  # Balanced for consistency and variation
        max_tokens: int = 1500,  # Increased for detailed analysis
        timeout: int = 45,  # Increased for longer responses
        openrouter_api_key: Optional[str] = None,
        openai_api_key: Optional[str] = None,
        fallback_model: str = ModelName.OPENAI_GPT4O_MINI
    ):
        """
        Initialize the LLM client with dual provider support.

        Args:
            model: Primary model (openai/gpt-4o-mini for OpenRouter - fast model)
            temperature: Sampling temperature 0.0-2.0 (default: 0.7 for varied responses)
            max_tokens: Maximum tokens in response (default: 1500 for detailed analysis)
            timeout: Request timeout in seconds (default: 45 for longer responses)
            openrouter_api_key: OpenRouter API key (defaults to OPENROUTER_API_KEY env)
            openai_api_key: OpenAI API key (defaults to OPENAI_API_KEY env)
            fallback_model: Fallback model (gpt-4o-mini for OpenAI)

        Raises:
            ValueError: If neither API key is provided
        """
        self.model = model
        self.fallback_model = fallback_model
        self.temperature = max(0.0, min(2.0, temperature))
        self.max_tokens = max_tokens
        self.timeout = timeout

        # Get API keys from parameters or environment
        self.openrouter_api_key = openrouter_api_key or os.getenv("OPENROUTER_API_KEY")
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")

        if not self.openrouter_api_key and not self.openai_api_key:
            raise ValueError(
                "At least one API key must be provided:\n"
                "- OPENROUTER_API_KEY environment variable (primary)\n"
                "- OPENAI_API_KEY environment variable (fallback)"
            )

        # Set API URLs
        self.openrouter_url = "https://openrouter.ai/api/v1/chat/completions"
        self.openai_url = "https://api.openai.com/v1/chat/completions"

        # Determine provider priority
        self.primary_provider = "openrouter" if self.openrouter_api_key else "openai"
        self.has_fallback = bool(self.openrouter_api_key and self.openai_api_key)

        logger.info(
            f"Initialized LLM client:\n"
            f"  Primary: {self.primary_provider} with model={model}\n"
            f"  Fallback: {'yes' if self.has_fallback else 'no'}\n"
            f"  Temperature: {temperature}, Max tokens: {max_tokens}"
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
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
        Get completion from LLM API with retry logic and fallback.

        This method tries OpenRouter first, then falls back to OpenAI if needed.

        Args:
            system_prompt: System message defining agent behavior
            user_prompt: User message with the actual task/question
            response_format: Optional response format (e.g., {"type": "json_object"})
            temperature: Override default temperature for this call
            max_tokens: Override default max_tokens for this call

        Returns:
            String response from the LLM

        Raises:
            LLMAPIError: If API returns an error
            LLMTimeoutError: If request times out
            LLMRateLimitError: If rate limit is exceeded
            LLMClientError: For other client-side errors
        """
        # Use instance defaults or override with parameters
        temp = temperature if temperature is not None else self.temperature
        max_tok = max_tokens if max_tokens is not None else self.max_tokens

        # Build request payload
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # Try primary provider (OpenRouter)
        if self.openrouter_api_key:
            try:
                logger.debug(f"Trying OpenRouter with model={self.model}")
                return await self._call_openrouter(
                    messages, response_format, temp, max_tok
                )
            except Exception as e:
                logger.warning(f"OpenRouter failed: {e}")
                if not self.has_fallback:
                    raise

        # Fallback to OpenAI if primary failed or not available
        if self.openai_api_key:
            try:
                logger.debug(f"Trying OpenAI fallback with model={self.fallback_model}")
                return await self._call_openai(
                    messages, response_format, temp, max_tok
                )
            except Exception as e:
                logger.error(f"OpenAI fallback also failed: {e}")
                raise

        # This should never happen due to init check, but just in case
        raise LLMClientError("No API providers available")

    async def _call_openrouter(
        self,
        messages: List[Dict],
        response_format: Optional[Dict],
        temperature: float,
        max_tokens: int
    ) -> str:
        """
        Call OpenRouter API.

        Args:
            messages: Chat messages
            response_format: Optional response format
            temperature: Temperature setting
            max_tokens: Max tokens setting

        Returns:
            Response content string

        Raises:
            LLMAPIError, LLMRateLimitError, asyncio.TimeoutError
        """
        payload = {
            "model": self.model,  # "openai/gpt-5-nano"
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        if response_format:
            payload["response_format"] = response_format

        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/ahp-humility",
            "X-Title": "AHP Humility Scoring System"
        }

        return await self._make_api_call(
            self.openrouter_url,
            payload,
            headers,
            "OpenRouter"
        )

    async def _call_openai(
        self,
        messages: List[Dict],
        response_format: Optional[Dict],
        temperature: float,
        max_tokens: int
    ) -> str:
        """
        Call OpenAI API (fallback).

        Args:
            messages: Chat messages
            response_format: Optional response format
            temperature: Temperature setting
            max_tokens: Max tokens setting

        Returns:
            Response content string

        Raises:
            LLMAPIError, LLMRateLimitError, asyncio.TimeoutError
        """
        payload = {
            "model": self.fallback_model,  # "gpt-5-nano"
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        if response_format:
            payload["response_format"] = response_format

        headers = {
            "Authorization": f"Bearer {self.openai_api_key}",
            "Content-Type": "application/json"
        }

        return await self._make_api_call(
            self.openai_url,
            payload,
            headers,
            "OpenAI"
        )

    async def _make_api_call(
        self,
        url: str,
        payload: Dict,
        headers: Dict,
        provider_name: str
    ) -> str:
        """
        Make the actual API call to specified provider.

        Args:
            url: API endpoint URL
            payload: Request payload with model, messages, etc.
            headers: Request headers
            provider_name: Provider name for logging

        Returns:
            Response content string

        Raises:
            LLMAPIError, LLMRateLimitError, asyncio.TimeoutError
        """
        timeout = aiohttp.ClientTimeout(total=self.timeout)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload, headers=headers) as response:
                # Read response body
                response_text = await response.text()

                # Handle different status codes
                if response.status == 200:
                    return await self._parse_success_response(response_text, provider_name)
                elif response.status == 429:
                    raise LLMRateLimitError(
                        f"{provider_name} rate limit exceeded: {response_text}"
                    )
                elif response.status >= 500:
                    raise LLMAPIError(
                        f"{provider_name} server error ({response.status}): {response_text}"
                    )
                else:
                    raise LLMAPIError(
                        f"{provider_name} API error ({response.status}): {response_text}"
                    )

    async def _parse_success_response(
        self,
        response_text: str,
        provider_name: str
    ) -> str:
        """
        Parse successful API response and extract content.

        Args:
            response_text: Raw response text from API
            provider_name: Provider name for logging

        Returns:
            Content string from the assistant's message

        Raises:
            LLMClientError: If response parsing fails
        """
        try:
            response_json = json.loads(response_text)

            # Extract content from response
            choices = response_json.get("choices", [])
            if not choices:
                raise LLMClientError(f"No choices in {provider_name} response")

            message = choices[0].get("message", {})
            content = message.get("content", "")

            # Handle reasoning models (gpt-5-nano, o1, etc.) that return empty content
            if not content:
                # Check for reasoning field (used by reasoning models)
                reasoning = message.get("reasoning", "")
                if reasoning:
                    logger.info(f"{provider_name} returned reasoning model response")
                    content = reasoning
                else:
                    # Check reasoning_details for summary
                    reasoning_details = message.get("reasoning_details", [])
                    if reasoning_details:
                        for detail in reasoning_details:
                            if detail.get("type") == "reasoning.summary":
                                content = detail.get("summary", "")
                                logger.info(f"{provider_name} using reasoning summary")
                                break

            if not content:
                raise LLMClientError(f"Empty content in {provider_name} response")

            # Log token usage
            usage = response_json.get("usage", {})
            if usage:
                logger.debug(
                    f"{provider_name} token usage - "
                    f"prompt: {usage.get('prompt_tokens', 0)}, "
                    f"completion: {usage.get('completion_tokens', 0)}, "
                    f"total: {usage.get('total_tokens', 0)}"
                )

            return content

        except json.JSONDecodeError as e:
            error_msg = f"Failed to parse {provider_name} JSON response: {str(e)}"
            logger.error(error_msg)
            raise LLMClientError(error_msg)

        except KeyError as e:
            error_msg = f"Missing expected key in {provider_name} response: {str(e)}"
            logger.error(error_msg)
            raise LLMClientError(error_msg)

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get JSON completion from LLM API.

        This is a convenience method that requests JSON format and
        automatically parses the response.

        Args:
            system_prompt: System message defining agent behavior
            user_prompt: User message with the actual task/question
            temperature: Override default temperature
            max_tokens: Override default max_tokens

        Returns:
            Parsed JSON response as dictionary

        Raises:
            LLMClientError: If response is not valid JSON
        """
        # Request JSON format
        response_format = {"type": "json_object"}

        # Get response
        response_text = await self.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_format=response_format,
            temperature=temperature,
            max_tokens=max_tokens
        )

        # Parse JSON
        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            error_msg = f"LLM returned invalid JSON: {str(e)}\nResponse: {response_text}"
            logger.error(error_msg)
            raise LLMClientError(error_msg)

    async def complete_batch(
        self,
        prompts: List[tuple[str, str]],
        response_format: Optional[Dict[str, Any]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> List[str]:
        """
        Process multiple prompts concurrently.

        Args:
            prompts: List of (system_prompt, user_prompt) tuples
            response_format: Optional response format for all prompts
            temperature: Override default temperature
            max_tokens: Override default max_tokens

        Returns:
            List of responses in the same order as prompts

        Raises:
            LLMClientError: If any request fails after retries
        """
        tasks = [
            self.complete(
                system_prompt=sys_prompt,
                user_prompt=user_prompt,
                response_format=response_format,
                temperature=temperature,
                max_tokens=max_tokens
            )
            for sys_prompt, user_prompt in prompts
        ]

        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Check for exceptions
            responses = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Batch request {i} failed: {result}")
                    raise result
                responses.append(result)

            return responses

        except Exception as e:
            error_msg = f"Batch completion failed: {str(e)}"
            logger.error(error_msg)
            raise LLMClientError(error_msg)

    def update_config(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[int] = None
    ) -> None:
        """
        Update client configuration.

        Args:
            model: New model name
            temperature: New temperature
            max_tokens: New max tokens
            timeout: New timeout in seconds
        """
        if model is not None:
            self.model = model
            logger.info(f"Updated model to {model}")

        if temperature is not None:
            self.temperature = max(0.0, min(2.0, temperature))
            logger.info(f"Updated temperature to {self.temperature}")

        if max_tokens is not None:
            self.max_tokens = max_tokens
            logger.info(f"Updated max_tokens to {max_tokens}")

        if timeout is not None:
            self.timeout = timeout
            logger.info(f"Updated timeout to {timeout}")

    async def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check by making a minimal API call to both providers.

        Returns:
            Dictionary with health status for each provider
        """
        status = {
            "openrouter": {"available": False, "error": None},
            "openai": {"available": False, "error": None}
        }

        # Test OpenRouter if key available
        if self.openrouter_api_key:
            try:
                await self.complete(
                    system_prompt="You are a helpful assistant.",
                    user_prompt="Say 'OK' if you can read this.",
                    max_tokens=10
                )
                status["openrouter"]["available"] = True
                logger.info("OpenRouter health check passed")
            except Exception as e:
                status["openrouter"]["error"] = str(e)
                logger.error(f"OpenRouter health check failed: {e}")

        # Test OpenAI if key available
        if self.openai_api_key:
            try:
                # Temporarily switch to OpenAI only
                temp_openrouter_key = self.openrouter_api_key
                self.openrouter_api_key = None

                await self.complete(
                    system_prompt="You are a helpful assistant.",
                    user_prompt="Say 'OK' if you can read this.",
                    max_tokens=10
                )
                status["openai"]["available"] = True
                logger.info("OpenAI health check passed")

                # Restore OpenRouter key
                self.openrouter_api_key = temp_openrouter_key
            except Exception as e:
                status["openai"]["error"] = str(e)
                logger.error(f"OpenAI health check failed: {e}")
                # Restore OpenRouter key even on error
                self.openrouter_api_key = temp_openrouter_key

        return status

    def __repr__(self) -> str:
        """String representation of client."""
        return (
            f"LLMClient(\n"
            f"  primary={self.primary_provider}, model={self.model}\n"
            f"  fallback={'yes' if self.has_fallback else 'no'}\n"
            f"  temperature={self.temperature}, max_tokens={self.max_tokens}\n"
            f")"
        )
