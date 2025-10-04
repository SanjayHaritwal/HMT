"""
LLM Client Service for OpenAI and OpenRouter API integration.

This module provides an async client for interacting with OpenAI's API directly
or via OpenRouter, which provides OpenAI-compatible endpoints for multiple LLM providers.
Built-in retry logic, error handling, and timeout management included.
"""

import os
import logging
import json
from typing import Optional, Dict, Any, List
from enum import Enum

import aiohttp
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)


logger = logging.getLogger(__name__)


class ModelName(str, Enum):
    """Supported model names (OpenRouter format: provider/model)."""
    # OpenAI models via OpenRouter
    GPT_4 = "openai/gpt-4"
    GPT_4_TURBO = "openai/gpt-4-turbo"
    GPT_4O = "openai/gpt-4o"
    GPT_4O_MINI = "openai/gpt-4o-mini"
    GPT_35_TURBO = "openai/gpt-3.5-turbo"

    # Anthropic models via OpenRouter
    CLAUDE_SONNET = "anthropic/claude-3-5-sonnet"
    CLAUDE_OPUS = "anthropic/claude-3-opus"

    # Google models via OpenRouter
    GEMINI_PRO = "google/gemini-pro"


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
    Async client for OpenAI and OpenRouter APIs with retry logic and error handling.

    This client handles:
    - Async API calls to OpenAI directly or via OpenRouter (OpenAI-compatible)
    - Automatic retries with exponential backoff
    - Timeout management
    - JSON response parsing
    - Error handling and logging

    Attributes:
        model: Model name (OpenAI format: gpt-4o, or OpenRouter format: provider/model)
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum tokens in response
        timeout: Request timeout in seconds
        api_key: OpenAI or OpenRouter API key
        base_url: API base URL (OpenAI or OpenRouter)
        provider: Which provider is being used ("openai" or "openrouter")
    """

    def __init__(
        self,
        model: str = ModelName.GPT_4,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        timeout: int = 30,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        """
        Initialize the LLM client.

        Args:
            model: Model name in OpenRouter format (default: openai/gpt-4)
            temperature: Sampling temperature 0.0-2.0 (default: 0.3)
            max_tokens: Maximum tokens in response (default: 2000)
            timeout: Request timeout in seconds (default: 30)
            api_key: API key (defaults to OPENAI_API_KEY or OPENROUTER_API_KEY env var)
            base_url: API base URL (defaults based on which API key is found)

        Raises:
            ValueError: If API key is not provided and not in environment
        """
        self.model = model
        self.temperature = max(0.0, min(2.0, temperature))
        self.max_tokens = max_tokens
        self.timeout = timeout

        # Get API key from parameter or environment (check OpenAI first, then OpenRouter)
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError(
                "API key must be provided via parameter or "
                "OPENAI_API_KEY or OPENROUTER_API_KEY environment variable"
            )

        # Determine which provider is being used
        self.provider = "openai" if os.getenv("OPENAI_API_KEY") and not api_key else "openrouter"

        # Set base URL based on provider
        if base_url:
            self.base_url = base_url
        elif self.provider == "openai":
            self.base_url = "https://api.openai.com/v1"
        else:
            self.base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

        self.api_url = f"{self.base_url}/chat/completions"

        logger.info(
            f"Initialized LLM client with model={model}, "
            f"temperature={temperature}, max_tokens={max_tokens}, "
            f"provider={self.provider}, base_url={self.base_url}"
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
        Get completion from OpenRouter API with retry logic.

        This method sends a chat completion request to OpenRouter's API and
        handles retries, timeouts, and error cases automatically.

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

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temp,
            "max_tokens": max_tok
        }

        # Add response format if specified (for JSON mode)
        if response_format:
            payload["response_format"] = response_format

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # Add OpenRouter-specific headers if using OpenRouter
        if self.provider == "openrouter":
            headers["HTTP-Referer"] = "http://localhost:3000"
            headers["X-Title"] = "AHP Humility Testing"

        logger.debug(
            f"Sending request to {self.provider}: model={self.model}, "
            f"temperature={temp}, max_tokens={max_tok}"
        )

        try:
            # Create timeout object
            timeout = aiohttp.ClientTimeout(total=self.timeout)

            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    self.api_url,
                    json=payload,
                    headers=headers
                ) as response:
                    # Read response body
                    response_text = await response.text()

                    # Handle different status codes
                    if response.status == 200:
                        return await self._parse_success_response(response_text)
                    elif response.status == 429:
                        raise LLMRateLimitError(
                            f"Rate limit exceeded: {response_text}"
                        )
                    elif response.status >= 500:
                        raise LLMAPIError(
                            f"{self.provider} server error ({response.status}): {response_text}"
                        )
                    else:
                        raise LLMAPIError(
                            f"API error ({response.status}): {response_text}"
                        )

        except aiohttp.ClientTimeout:
            error_msg = f"Request timed out after {self.timeout} seconds"
            logger.error(error_msg)
            raise LLMTimeoutError(error_msg)

        except aiohttp.ClientError as e:
            error_msg = f"HTTP client error: {str(e)}"
            logger.error(error_msg)
            raise LLMAPIError(error_msg)

        except (LLMAPIError, LLMTimeoutError, LLMRateLimitError):
            # Re-raise our custom exceptions
            raise

        except Exception as e:
            error_msg = f"Unexpected error during API call: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise LLMClientError(error_msg)

    async def _parse_success_response(self, response_text: str) -> str:
        """
        Parse successful API response and extract content.

        Args:
            response_text: Raw response text from API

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
                raise LLMClientError("No choices in API response")

            message = choices[0].get("message", {})
            content = message.get("content", "")

            if not content:
                raise LLMClientError("Empty content in API response")

            # Log token usage
            usage = response_json.get("usage", {})
            if usage:
                logger.debug(
                    f"Token usage - prompt: {usage.get('prompt_tokens', 0)}, "
                    f"completion: {usage.get('completion_tokens', 0)}, "
                    f"total: {usage.get('total_tokens', 0)}"
                )

            return content

        except json.JSONDecodeError as e:
            error_msg = f"Failed to parse JSON response: {str(e)}"
            logger.error(error_msg)
            raise LLMClientError(error_msg)

        except KeyError as e:
            error_msg = f"Missing expected key in response: {str(e)}"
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
        Get JSON completion from OpenRouter API.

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
        import asyncio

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

    async def health_check(self) -> bool:
        """
        Perform a health check by making a minimal API call.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            await self.complete(
                system_prompt="You are a helpful assistant.",
                user_prompt="Say 'OK' if you can read this.",
                max_tokens=10
            )
            logger.info("LLM client health check passed")
            return True
        except Exception as e:
            logger.error(f"LLM client health check failed: {e}")
            return False

    def __repr__(self) -> str:
        """String representation of client."""
        return (
            f"LLMClient(model={self.model}, "
            f"temperature={self.temperature}, "
            f"max_tokens={self.max_tokens}, "
            f"timeout={self.timeout})"
        )
