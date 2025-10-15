# """
# LLM Client Service with OpenRouter primary and OpenAI fallback.

# This module provides an async client for LLM API calls with dual-provider support:
# - PRIMARY: OpenRouter API with model "openai/gpt-5-mini"
# - FALLBACK: OpenAI API with model "gpt-5-mini"
# Built-in retry logic, error handling, and automatic failover included.
# """

# import os
# import logging
# import json
# import asyncio
# from typing import Optional, Dict, Any, List
# from enum import Enum
# from pathlib import Path

# import aiohttp

# # Load .env file if it exists
# try:
#     from dotenv import load_dotenv
#     env_path = Path(__file__).parent.parent.parent.parent / '.env'
#     if env_path.exists():
#         load_dotenv(env_path)
#         logging.debug(f"Loaded environment from {env_path}")
# except ImportError:
#     # dotenv not installed, will use system environment variables
#     pass

# from tenacity import (
#     retry,
#     stop_after_attempt,
#     wait_exponential,
#     retry_if_exception_type,
#     before_sleep_log
# )


# logger = logging.getLogger(__name__)


# class ModelName(str, Enum):
#     """Supported model names."""
#     # Primary: OpenRouter format
#     OPENROUTER_GPT5_NANO = "openai/gpt-5-mini"  # Reasoning model
    

#     # Fallback: OpenAI direct format
#     OPENAI_GPT5_NANO = "gpt-5-mini"  # Reasoning model


# class LLMClientError(Exception):
#     """Base exception for LLM client errors."""
#     pass


# class LLMAPIError(LLMClientError):
#     """Exception for API-related errors."""
#     pass


# class LLMTimeoutError(LLMClientError):
#     """Exception for timeout errors."""
#     pass


# class LLMRateLimitError(LLMClientError):
#     """Exception for rate limit errors."""
#     pass


# class LLMClient:
#     """
#     Async client for LLM APIs with OpenRouter primary and OpenAI fallback.

#     This client handles:
#     - PRIMARY: OpenRouter API calls with model "openai/gpt-5-mini"
#     - FALLBACK: OpenAI API calls with model "gpt-5-mini" (if OpenRouter fails)
#     - Automatic retries with exponential backoff
#     - Timeout management
#     - JSON response parsing
#     - Error handling and logging

#     Attributes:
#         model: Primary model name (openai/gpt-5-mini for OpenRouter)
#         fallback_model: Fallback model (gpt-5-mini for OpenAI)
#         temperature: Sampling temperature (0.0-2.0)
#         max_tokens: Maximum tokens in response
#         timeout: Request timeout in seconds
#         openrouter_api_key: OpenRouter API key
#         openai_api_key: OpenAI API key (fallback)
#         openrouter_url: OpenRouter API endpoint
#         openai_url: OpenAI API endpoint
#     """

#     def __init__(
#         self,
#         model: str = ModelName.OPENROUTER_GPT5O_MINI,
#         temperature=0.3,  # Balanced for consistency and variation
#         max_tokens: int = 1500,  # Increased for detailed analysis
#         timeout: int = 45,  # Increased for longer responses
#         openrouter_api_key: Optional[str] = None,
#         openai_api_key: Optional[str] = None,
#         fallback_model: str = ModelName.OPENAI_GPT5O_MINI
#     ):
#         """
#         Initialize the LLM client with dual provider support.

#         Args:
#             model: Primary model (openai/gpt-5-mini for OpenRouter - fast model)
#             temperature: Sampling temperature 0.0-2.0 (default: 0.7 for varied responses)
#             max_tokens: Maximum tokens in response (default: 1500 for detailed analysis)
#             timeout: Request timeout in seconds (default: 45 for longer responses)
#             openrouter_api_key: OpenRouter API key (defaults to OPENROUTER_API_KEY env)
#             openai_api_key: OpenAI API key (defaults to OPENAI_API_KEY env)
#             fallback_model: Fallback model (gpt-5-mini for OpenAI)

#         Raises:
#             ValueError: If neither API key is provided
#         """
#         self.model = model
#         self.fallback_model = fallback_model
#         self.temperature = max(0.0, min(2.0, temperature))
#         self.max_tokens = max_tokens
#         self.timeout = timeout

#         # Get API keys from parameters or environment
#         self.openrouter_api_key = openrouter_api_key or os.getenv("OPENROUTER_API_KEY")
#         self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")

#         if not self.openrouter_api_key and not self.openai_api_key:
#             raise ValueError(
#                 "At least one API key must be provided:\n"
#                 "- OPENROUTER_API_KEY environment variable (primary)\n"
#                 "- OPENAI_API_KEY environment variable (fallback)"
#             )

#         # Set API URLs
#         self.openrouter_url = "https://openrouter.ai/api/v1/chat/completions"
#         self.openai_url = "https://api.openai.com/v1/chat/completions"

#         # Determine provider priority
#         self.primary_provider = "openrouter" if self.openrouter_api_key else "openai"
#         self.has_fallback = bool(self.openrouter_api_key and self.openai_api_key)

#         logger.info(
#             f"Initialized LLM client:\n"
#             f"  Primary: {self.primary_provider} with model={model}\n"
#             f"  Fallback: {'yes' if self.has_fallback else 'no'}\n"
#             f"  Temperature: {temperature}, Max tokens: {max_tokens}"
#         )

#     @retry(
#         stop=stop_after_attempt(3),
#         wait=wait_exponential(multiplier=1, min=2, max=10),
#         retry=retry_if_exception_type((LLMAPIError, LLMRateLimitError, aiohttp.ClientError)),
#         before_sleep=before_sleep_log(logger, logging.WARNING)
#     )
#     async def complete(
#         self,
#         system_prompt: str,
#         user_prompt: str,
#         response_format: Optional[Dict[str, Any]] = None,
#         temperature: Optional[float] = None,
#         max_tokens: Optional[int] = None
#     ) -> str:
#         """
#         Get completion from LLM API with retry logic and fallback.

#         This method tries OpenRouter first, then falls back to OpenAI if needed.

#         Args:
#             system_prompt: System message defining agent behavior
#             user_prompt: User message with the actual task/question
#             response_format: Optional response format (e.g., {"type": "json_object"})
#             temperature: Override default temperature for this call
#             max_tokens: Override default max_tokens for this call

#         Returns:
#             String response from the LLM

#         Raises:
#             LLMAPIError: If API returns an error
#             LLMTimeoutError: If request times out
#             LLMRateLimitError: If rate limit is exceeded
#             LLMClientError: For other client-side errors
#         """
#         # Use instance defaults or override with parameters
#         temp = temperature if temperature is not None else self.temperature
#         max_tok = max_tokens if max_tokens is not None else self.max_tokens

#         # Build request payload
#         messages = [
#             {"role": "system", "content": system_prompt},
#             {"role": "user", "content": user_prompt}
#         ]

#         # Try primary provider (OpenRouter)
#         if self.openrouter_api_key:
#             try:
#                 logger.debug(f"Trying OpenRouter with model={self.model}")
#                 return await self._call_openrouter(
#                     messages, response_format, temp, max_tok
#                 )
#             except Exception as e:
#                 logger.warning(f"OpenRouter failed: {e}")
#                 if not self.has_fallback:
#                     raise

#         # Fallback to OpenAI if primary failed or not available
#         if self.openai_api_key:
#             try:
#                 logger.debug(f"Trying OpenAI fallback with model={self.fallback_model}")
#                 return await self._call_openai(
#                     messages, response_format, temp, max_tok
#                 )
#             except Exception as e:
#                 logger.error(f"OpenAI fallback also failed: {e}")
#                 raise

#         # This should never happen due to init check, but just in case
#         raise LLMClientError("No API providers available")

#     async def _call_openrouter(
#         self,
#         messages: List[Dict],
#         response_format: Optional[Dict],
#         temperature: float,
#         max_tokens: int
#     ) -> str:
#         """
#         Call OpenRouter API.

#         Args:
#             messages: Chat messages
#             response_format: Optional response format
#             temperature: Temperature setting
#             max_tokens: Max tokens setting

#         Returns:
#             Response content string

#         Raises:
#             LLMAPIError, LLMRateLimitError, asyncio.TimeoutError
#         """
#         payload = {
#             "model": self.model,  # "openai/gpt-5-nano"
#             "messages": messages,
#             "temperature": temperature,
#             "max_tokens": max_tokens
#         }

#         if response_format:
#             payload["response_format"] = response_format

#         headers = {
#             "Authorization": f"Bearer {self.openrouter_api_key}",
#             "Content-Type": "application/json",
#             "HTTP-Referer": "https://github.com/ahp-humility",
#             "X-Title": "AHP Humility Scoring System"
#         }

#         return await self._make_api_call(
#             self.openrouter_url,
#             payload,
#             headers,
#             "OpenRouter"
#         )

#     async def _call_openai(
#         self,
#         messages: List[Dict],
#         response_format: Optional[Dict],
#         temperature: float,
#         max_tokens: int
#     ) -> str:
#         """
#         Call OpenAI API (fallback).

#         Args:
#             messages: Chat messages
#             response_format: Optional response format
#             temperature: Temperature setting
#             max_tokens: Max tokens setting

#         Returns:
#             Response content string

#         Raises:
#             LLMAPIError, LLMRateLimitError, asyncio.TimeoutError
#         """
#         payload = {
#             "model": self.fallback_model,  # "gpt-5-nano"
#             "messages": messages,
#             "temperature": temperature,
#             "max_tokens": max_tokens
#         }

#         if response_format:
#             payload["response_format"] = response_format

#         headers = {
#             "Authorization": f"Bearer {self.openai_api_key}",
#             "Content-Type": "application/json"
#         }

#         return await self._make_api_call(
#             self.openai_url,
#             payload,
#             headers,
#             "OpenAI"
#         )

#     async def _make_api_call(
#         self,
#         url: str,
#         payload: Dict,
#         headers: Dict,
#         provider_name: str
#     ) -> str:
#         """
#         Make the actual API call to specified provider.

#         Args:
#             url: API endpoint URL
#             payload: Request payload with model, messages, etc.
#             headers: Request headers
#             provider_name: Provider name for logging

#         Returns:
#             Response content string

#         Raises:
#             LLMAPIError, LLMRateLimitError, asyncio.TimeoutError
#         """
#         timeout = aiohttp.ClientTimeout(total=self.timeout)

#         async with aiohttp.ClientSession(timeout=timeout) as session:
#             async with session.post(url, json=payload, headers=headers) as response:
#                 # Read response body
#                 response_text = await response.text()

#                 # Handle different status codes
#                 if response.status == 200:
#                     return await self._parse_success_response(response_text, provider_name)
#                 elif response.status == 429:
#                     raise LLMRateLimitError(
#                         f"{provider_name} rate limit exceeded: {response_text}"
#                     )
#                 elif response.status >= 500:
#                     raise LLMAPIError(
#                         f"{provider_name} server error ({response.status}): {response_text}"
#                     )
#                 else:
#                     raise LLMAPIError(
#                         f"{provider_name} API error ({response.status}): {response_text}"
#                     )

#     async def _parse_success_response(
#         self,
#         response_text: str,
#         provider_name: str
#     ) -> str:
#         """
#         Parse successful API response and extract content.

#         Args:
#             response_text: Raw response text from API
#             provider_name: Provider name for logging

#         Returns:
#             Content string from the assistant's message

#         Raises:
#             LLMClientError: If response parsing fails
#         """
#         try:
#             response_json = json.loads(response_text)

#             # Extract content from response
#             choices = response_json.get("choices", [])
#             if not choices:
#                 raise LLMClientError(f"No choices in {provider_name} response")

#             message = choices[0].get("message", {})
#             content = message.get("content", "")

#             # Handle reasoning models (gpt-5-nano, o1, etc.) that return empty content
#             if not content:
#                 # Check for reasoning field (used by reasoning models)
#                 reasoning = message.get("reasoning", "")
#                 if reasoning:
#                     logger.info(f"{provider_name} returned reasoning model response")
#                     content = reasoning
#                 else:
#                     # Check reasoning_details for summary
#                     reasoning_details = message.get("reasoning_details", [])
#                     if reasoning_details:
#                         for detail in reasoning_details:
#                             if detail.get("type") == "reasoning.summary":
#                                 content = detail.get("summary", "")
#                                 logger.info(f"{provider_name} using reasoning summary")
#                                 break

#             if not content:
#                 raise LLMClientError(f"Empty content in {provider_name} response")

#             # Log token usage
#             usage = response_json.get("usage", {})
#             if usage:
#                 logger.debug(
#                     f"{provider_name} token usage - "
#                     f"prompt: {usage.get('prompt_tokens', 0)}, "
#                     f"completion: {usage.get('completion_tokens', 0)}, "
#                     f"total: {usage.get('total_tokens', 0)}"
#                 )

#             return content

#         except json.JSONDecodeError as e:
#             error_msg = f"Failed to parse {provider_name} JSON response: {str(e)}"
#             logger.error(error_msg)
#             raise LLMClientError(error_msg)

#         except KeyError as e:
#             error_msg = f"Missing expected key in {provider_name} response: {str(e)}"
#             logger.error(error_msg)
#             raise LLMClientError(error_msg)

#     async def complete_json(
#         self,
#         system_prompt: str,
#         user_prompt: str,
#         temperature: Optional[float] = None,
#         max_tokens: Optional[int] = None
#     ) -> Dict[str, Any]:
#         """
#         Get JSON completion from LLM API.

#         This is a convenience method that requests JSON format and
#         automatically parses the response.

#         Args:
#             system_prompt: System message defining agent behavior
#             user_prompt: User message with the actual task/question
#             temperature: Override default temperature
#             max_tokens: Override default max_tokens

#         Returns:
#             Parsed JSON response as dictionary

#         Raises:
#             LLMClientError: If response is not valid JSON
#         """
#         # Request JSON format
#         response_format = {"type": "json_object"}

#         # Get response
#         response_text = await self.complete(
#             system_prompt=system_prompt,
#             user_prompt=user_prompt,
#             response_format=response_format,
#             temperature=temperature,
#             max_tokens=max_tokens
#         )

#         # Parse JSON
#         try:
#             return json.loads(response_text)
#         except json.JSONDecodeError as e:
#             error_msg = f"LLM returned invalid JSON: {str(e)}\nResponse: {response_text}"
#             logger.error(error_msg)
#             raise LLMClientError(error_msg)

#     async def complete_batch(
#         self,
#         prompts: List[tuple[str, str]],
#         response_format: Optional[Dict[str, Any]] = None,
#         temperature: Optional[float] = None,
#         max_tokens: Optional[int] = None
#     ) -> List[str]:
#         """
#         Process multiple prompts concurrently.

#         Args:
#             prompts: List of (system_prompt, user_prompt) tuples
#             response_format: Optional response format for all prompts
#             temperature: Override default temperature
#             max_tokens: Override default max_tokens

#         Returns:
#             List of responses in the same order as prompts

#         Raises:
#             LLMClientError: If any request fails after retries
#         """
#         tasks = [
#             self.complete(
#                 system_prompt=sys_prompt,
#                 user_prompt=user_prompt,
#                 response_format=response_format,
#                 temperature=temperature,
#                 max_tokens=max_tokens
#             )
#             for sys_prompt, user_prompt in prompts
#         ]

#         try:
#             results = await asyncio.gather(*tasks, return_exceptions=True)

#             # Check for exceptions
#             responses = []
#             for i, result in enumerate(results):
#                 if isinstance(result, Exception):
#                     logger.error(f"Batch request {i} failed: {result}")
#                     raise result
#                 responses.append(result)

#             return responses

#         except Exception as e:
#             error_msg = f"Batch completion failed: {str(e)}"
#             logger.error(error_msg)
#             raise LLMClientError(error_msg)

#     def update_config(
#         self,
#         model: Optional[str] = None,
#         temperature: Optional[float] = None,
#         max_tokens: Optional[int] = None,
#         timeout: Optional[int] = None
#     ) -> None:
#         """
#         Update client configuration.

#         Args:
#             model: New model name
#             temperature: New temperature
#             max_tokens: New max tokens
#             timeout: New timeout in seconds
#         """
#         if model is not None:
#             self.model = model
#             logger.info(f"Updated model to {model}")

#         if temperature is not None:
#             self.temperature = max(0.0, min(2.0, temperature))
#             logger.info(f"Updated temperature to {self.temperature}")

#         if max_tokens is not None:
#             self.max_tokens = max_tokens
#             logger.info(f"Updated max_tokens to {max_tokens}")

#         if timeout is not None:
#             self.timeout = timeout
#             logger.info(f"Updated timeout to {timeout}")

#     async def health_check(self) -> Dict[str, Any]:
#         """
#         Perform a health check by making a minimal API call to both providers.

#         Returns:
#             Dictionary with health status for each provider
#         """
#         status = {
#             "openrouter": {"available": False, "error": None},
#             "openai": {"available": False, "error": None}
#         }

#         # Test OpenRouter if key available
#         if self.openrouter_api_key:
#             try:
#                 await self.complete(
#                     system_prompt="You are a helpful assistant.",
#                     user_prompt="Say 'OK' if you can read this.",
#                     max_tokens=10
#                 )
#                 status["openrouter"]["available"] = True
#                 logger.info("OpenRouter health check passed")
#             except Exception as e:
#                 status["openrouter"]["error"] = str(e)
#                 logger.error(f"OpenRouter health check failed: {e}")

#         # Test OpenAI if key available
#         if self.openai_api_key:
#             try:
#                 # Temporarily switch to OpenAI only
#                 temp_openrouter_key = self.openrouter_api_key
#                 self.openrouter_api_key = None

#                 await self.complete(
#                     system_prompt="You are a helpful assistant.",
#                     user_prompt="Say 'OK' if you can read this.",
#                     max_tokens=10
#                 )
#                 status["openai"]["available"] = True
#                 logger.info("OpenAI health check passed")

#                 # Restore OpenRouter key
#                 self.openrouter_api_key = temp_openrouter_key
#             except Exception as e:
#                 status["openai"]["error"] = str(e)
#                 logger.error(f"OpenAI health check failed: {e}")
#                 # Restore OpenRouter key even on error
#                 self.openrouter_api_key = temp_openrouter_key

#         return status

#     def __repr__(self) -> str:
#         """String representation of client."""
#         return (
#             f"LLMClient(\n"
#             f"  primary={self.primary_provider}, model={self.model}\n"
#             f"  fallback={'yes' if self.has_fallback else 'no'}\n"
#             f"  temperature={self.temperature}, max_tokens={self.max_tokens}\n"
#             f")"
#         )















# """
# LLM Client Service with OpenAI primary and OpenRouter fallback.

# This module provides an async client for LLM API calls with dual-provider support:
# - PRIMARY: OpenAI API with model "gpt-5-mini"
# - FALLBACK: OpenRouter API with model "openai/gpt-5-mini"
# Includes retry logic, error handling, structured JSON mode, and automatic failover.
# """

# import os
# import logging
# import json
# import asyncio
# from typing import Optional, Dict, Any, List
# from enum import Enum
# from pathlib import Path
# import aiohttp

# # Load .env file if present
# try:
#     from dotenv import load_dotenv
#     env_path = Path(__file__).parent.parent.parent.parent / '.env'
#     if env_path.exists():
#         load_dotenv(env_path)
#         logging.debug(f"Loaded environment from {env_path}")
# except ImportError:
#     pass

# from tenacity import (
#     retry,
#     stop_after_attempt,
#     wait_exponential,
#     retry_if_exception_type,
#     before_sleep_log
# )

# logger = logging.getLogger(__name__)


# class ModelName(str, Enum):
#     """Supported model names."""
#     OPENAI_GPT5_MINI = "gpt-5-mini"           # Primary OpenAI model
#     OPENROUTER_GPT5_MINI = "openai/gpt-5-mini"  # Fallback model on OpenRouter


# class LLMClientError(Exception):
#     pass


# class LLMAPIError(LLMClientError):
#     pass


# class LLMTimeoutError(LLMClientError):
#     pass


# class LLMRateLimitError(LLMClientError):
#     pass


# class LLMClient:
#     """
#     Async client for LLM APIs with OpenAI primary and OpenRouter fallback.
#     """

#     def __init__(
#         self,
#         model: str = ModelName.OPENAI_GPT5_MINI,
#         temperature=0.3,
#         max_tokens: int = 1500,
#         timeout: int = 45,
#         openai_api_key: Optional[str] = None,
#         openrouter_api_key: Optional[str] = None,
#         fallback_model: str = ModelName.OPENROUTER_GPT5_MINI
#     ):
#         self.model = model
#         self.fallback_model = fallback_model
#         self.temperature = max(0.0, min(2.0, temperature))
#         self.max_tokens = max_tokens
#         self.timeout = timeout

#         # Load API keys
#         self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
#         self.openrouter_api_key = openrouter_api_key or os.getenv("OPENROUTER_API_KEY")

#         if not self.openai_api_key and not self.openrouter_api_key:
#             raise ValueError(
#                 "At least one API key must be provided:\n"
#                 "- OPENAI_API_KEY (primary)\n"
#                 "- OPENROUTER_API_KEY (fallback)"
#             )

#         # API endpoints
#         self.openai_url = "https://api.openai.com/v1/chat/completions"
#         self.openrouter_url = "https://openrouter.ai/api/v1/chat/completions"

#         # Provider priority
#         self.primary_provider = "openai" if self.openai_api_key else "openrouter"
#         self.has_fallback = bool(self.openai_api_key and self.openrouter_api_key)

#         logger.info(
#             f"Initialized LLM client:\n"
#             f"  Primary: {self.primary_provider} with model={model}\n"
#             f"  Fallback: {'yes' if self.has_fallback else 'no'}\n"
#             f"  Temperature: {temperature}, Max tokens: {max_tokens}"
#         )

#     @retry(
#         stop=stop_after_attempt(3),
#         wait=wait_exponential(multiplier=1, min=2, max=10),
#         retry=retry_if_exception_type((LLMAPIError, LLMRateLimitError, aiohttp.ClientError)),
#         before_sleep=before_sleep_log(logger, logging.WARNING)
#     )
#     async def complete(
#         self,
#         system_prompt: str,
#         user_prompt: str,
#         response_format: Optional[Dict[str, Any]] = None,
#         temperature: Optional[float] = None,
#         max_tokens: Optional[int] = None
#     ) -> str:
#         temp = temperature if temperature is not None else self.temperature
#         max_tok = max_tokens if max_tokens is not None else self.max_tokens

#         messages = [
#             {"role": "system", "content": system_prompt},
#             {"role": "user", "content": user_prompt}
#         ]

#         # Try OpenAI first (primary)
#         if self.openai_api_key:
#             try:
#                 logger.debug(f"Trying OpenAI primary with model={self.model}")
#                 return await self._call_openai(messages, response_format, temp, max_tok)
#             except Exception as e:
#                 logger.warning(f"OpenAI primary failed: {e}")
#                 if not self.has_fallback:
#                     raise

#         # Fallback: OpenRouter
#         if self.openrouter_api_key:
#             try:
#                 logger.debug(f"Trying OpenRouter fallback with model={self.fallback_model}")
#                 return await self._call_openrouter(messages, response_format, temp, max_tok)
#             except Exception as e:
#                 logger.error(f"OpenRouter fallback also failed: {e}")
#                 raise

#         raise LLMClientError("No API providers available")

#     async def _call_openai(
#         self,
#         messages: List[Dict],
#         response_format: Optional[Dict],
#         temperature: float,
#         max_tokens: int
#     ) -> str:
#         """
#         Call OpenAI API via chat.completions.create (supports response_format).
#         Uses max_completion_tokens per OpenAI's latest API documentation.
#         """
#         payload = {
#             "model": self.model,
#             "messages": messages,
#             "temperature": temperature,
#             "max_tokens": max_tokens  # Updated from max_tokens to max_completion_tokens
#         }

#         if response_format:
#             payload["response_format"] = response_format  # Supported here

#         headers = {
#             "Authorization": f"Bearer {self.openai_api_key}",
#             "Content-Type": "application/json"
#         }

#         return await self._make_api_call(self.openai_url, payload, headers, "OpenAI")

#     async def _call_openrouter(
#         self,
#         messages: List[Dict],
#         response_format: Optional[Dict],
#         temperature: float,
#         max_tokens: int
#     ) -> str:
#         """
#         Call OpenRouter API (fallback).
#         """
#         payload = {
#             "model": self.fallback_model,
#             "messages": messages,
#             "temperature": temperature,
#             "max_tokens": max_tokens
#         }

#         # OpenRouter does NOT support response_format reliably — omit for safety
#         headers = {
#             "Authorization": f"Bearer {self.openrouter_api_key}",
#             "Content-Type": "application/json",
#             "HTTP-Referer": "https://github.com/ahp-humility",
#             "X-Title": "AHP Humility Scoring System"
#         }

#         return await self._make_api_call(self.openrouter_url, payload, headers, "OpenRouter")

#     async def _make_api_call(self, url: str, payload: Dict, headers: Dict, provider_name: str) -> str:
#         timeout = aiohttp.ClientTimeout(total=self.timeout)
#         async with aiohttp.ClientSession(timeout=timeout) as session:
#             async with session.post(url, json=payload, headers=headers) as response:
#                 response_text = await response.text()
#                 if response.status == 200:
#                     return await self._parse_success_response(response_text, provider_name)
#                 elif response.status == 429:
#                     raise LLMRateLimitError(f"{provider_name} rate limit exceeded: {response_text}")
#                 elif response.status >= 500:
#                     raise LLMAPIError(f"{provider_name} server error ({response.status}): {response_text}")
#                 else:
#                     raise LLMAPIError(f"{provider_name} API error ({response.status}): {response_text}")

#     async def _parse_success_response(self, response_text: str, provider_name: str) -> str:
#         try:
#             response_json = json.loads(response_text)
#             choices = response_json.get("choices", [])
#             if not choices:
#                 raise LLMClientError(f"No choices in {provider_name} response")

#             message = choices[0].get("message", {})
#             content = message.get("content", "")

#             if not content:
#                 reasoning = message.get("reasoning", "")
#                 if reasoning:
#                     content = reasoning
#                 else:
#                     reasoning_details = message.get("reasoning_details", [])
#                     if reasoning_details:
#                         for detail in reasoning_details:
#                             if detail.get("type") == "reasoning.summary":
#                                 content = detail.get("summary", "")
#                                 break

#             if not content:
#                 raise LLMClientError(f"Empty content in {provider_name} response")

#             return content

#         except json.JSONDecodeError as e:
#             raise LLMClientError(f"Failed to parse {provider_name} JSON response: {e}")
#         except KeyError as e:
#             raise LLMClientError(f"Missing expected key in {provider_name} response: {e}")

#     async def complete_json(
#         self,
#         system_prompt: str,
#         user_prompt: str,
#         temperature: Optional[float] = None,
#         max_tokens: Optional[int] = None
#     ) -> Dict[str, Any]:
#         """
#         Get structured JSON response from the LLM.
#         """
#         response_format = {"type": "json_object"}
#         response_text = await self.complete(
#             system_prompt=system_prompt,
#             user_prompt=user_prompt,
#             response_format=response_format,
#             temperature=temperature,
#             max_tokens=max_tokens
#         )

#         try:
#             return json.loads(response_text)
#         except json.JSONDecodeError as e:
#             raise LLMClientError(f"Invalid JSON: {e}\nResponse: {response_text}")

#     def __repr__(self) -> str:
#         return (
#             f"LLMClient(primary={self.primary_provider}, "
#             f"model={self.model}, fallback={'yes' if self.has_fallback else 'no'})"
#         )



# #openai api key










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