"""
LLM Client Service with OpenAI primary and OpenRouter fallback.

This module provides an async client for LLM API calls with dual-provider support
using the OpenAI SDK. The client prefers OpenAI when available and falls back to
OpenRouter as needed with minimal retries to avoid authentication storms.
"""

import asyncio
import inspect
import json
import logging
import os
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from openai import OpenAI

try:
    from openai import (
        APIConnectionError,
        APIStatusError,
        APITimeoutError,
        AuthenticationError,
        BadRequestError,
        RateLimitError,
    )
except ImportError:  # pragma: no cover
    class OpenAIError(Exception):
        """Fallback OpenAI error base when detailed exceptions unavailable."""

    APIConnectionError = APIStatusError = APITimeoutError = AuthenticationError = BadRequestError = RateLimitError = OpenAIError  # type: ignore[misc]

# Load .env file if it exists for local development
try:
    from dotenv import load_dotenv

    env_path = Path(__file__).parent.parent.parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        logging.debug("Loaded environment from %s", env_path)
except ImportError:  # pragma: no cover
    pass

_LOG = logging.getLogger(__name__)
logger = _LOG


def _build_openrouter_client(api_key: Optional[str], timeout: Optional[int], max_retries: int) -> Optional[OpenAI]:
    key = (api_key or os.getenv("OPENROUTER_API_KEY") or "").strip()
    if not key:
        return None

    base = (os.getenv("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1").strip()
    headers: Dict[str, str] = {}
    referer = os.getenv("OPENROUTER_HTTP_REFERER")
    if referer:
        headers["HTTP-Referer"] = referer.strip()
    title = os.getenv("OPENROUTER_X_TITLE")
    if title:
        headers["X-Title"] = title.strip()

    kwargs: Dict[str, Any] = {
        "api_key": key,
        "base_url": base,
        "max_retries": max(0, max_retries),
    }
    if timeout is not None:
        kwargs["timeout"] = timeout
    if headers:
        kwargs["default_headers"] = headers

    return OpenAI(**kwargs)


def _build_openai_client(api_key: Optional[str], timeout: Optional[int], max_retries: int) -> Optional[OpenAI]:
    key = (api_key or os.getenv("OPENAI_API_KEY") or "").strip()
    if not key:
        return None

    kwargs: Dict[str, Any] = {
        "api_key": key,
        "max_retries": max(0, max_retries),
    }

    base = os.getenv("OPENAI_BASE_URL")
    if base:
        kwargs["base_url"] = base.strip()

    org = os.getenv("OPENAI_ORG") or os.getenv("OPENAI_ORGANIZATION")
    if org:
        kwargs["organization"] = org.strip()

    project = os.getenv("OPENAI_PROJECT") or os.getenv("OPENAI_PROJECT_ID")
    if project:
        kwargs["project"] = project.strip()

    if timeout is not None:
        kwargs["timeout"] = timeout

    return OpenAI(**kwargs)


def _norm_model(model: Optional[str], provider: str) -> Optional[str]:
    if not model:
        return model

    m = model
    if m.lower() == "gpt_5-mini":
        m = "gpt-5-mini"

    if provider == "openai":
        return m.split("/", 1)[1] if "/" in m else m

    if "/" not in m:
        return f"openai/{m}"
    return m


class LLMClientError(Exception):
    """Base exception for LLM client errors."""


class LLMAPIError(LLMClientError):
    """Exception for API-related errors."""


class LLMTimeoutError(LLMClientError):
    """Exception for timeout errors."""


class LLMRateLimitError(LLMClientError):
    """Exception for rate limit errors."""


class ModelName(str, Enum):
    """Supported model names."""

    OPENROUTER_GPT5_MINI = "openai/gpt-5-mini"
    OPENROUTER_GPT5_NANO = "openai/gpt-5-nano"
    OPENROUTER_GPT35_TURBO = "openai/gpt-3.5-turbo"

    OPENAI_GPT5_MINI = "gpt-5-mini"
    OPENAI_GPT5_NANO = "gpt-5-nano"
    OPENAI_GPT35_TURBO = "gpt-3.5-turbo"


def _response_to_text(response: Any) -> str:
    if response is None:
        raise LLMClientError("Empty response from LLM provider")

    output_text = getattr(response, "output_text", None)
    if isinstance(output_text, str) and output_text.strip():
        return output_text

    parts: List[str] = []
    output = getattr(response, "output", None)
    if output:
        for item in output:
            content_list = getattr(item, "content", None) or []
            for content in content_list:
                text_obj = getattr(content, "text", None)
                if isinstance(text_obj, str):
                    parts.append(text_obj)
                elif hasattr(text_obj, "value"):
                    value = getattr(text_obj, "value")
                    if value:
                        parts.append(value)
                elif isinstance(text_obj, dict):
                    value = text_obj.get("value") or text_obj.get("text")
                    if value:
                        parts.append(str(value))
                value_attr = getattr(content, "value", None)
                if isinstance(value_attr, str):
                    parts.append(value_attr)
        if parts:
            return "".join(parts)

    choices = getattr(response, "choices", None)
    if choices:
        first = choices[0]
        message = getattr(first, "message", None)
        if isinstance(message, dict):
            content = message.get("content")
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                choice_parts: List[str] = []
                for segment in content:
                    if isinstance(segment, str):
                        choice_parts.append(segment)
                    elif isinstance(segment, dict):
                        value = segment.get("text") or segment.get("value")
                        if value:
                            choice_parts.append(str(value))
                if choice_parts:
                    return "".join(choice_parts)
        elif hasattr(message, "content"):
            content = message.content
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                choice_parts: List[str] = []
                for segment in content:
                    text_value = getattr(segment, "text", None)
                    if isinstance(text_value, str):
                        choice_parts.append(text_value)
                    elif hasattr(text_value, "value"):
                        value = getattr(text_value, "value")
                        if value:
                            choice_parts.append(value)
                    elif isinstance(segment, dict):
                        value = segment.get("text") or segment.get("value")
                        if value:
                            choice_parts.append(str(value))
                if choice_parts:
                    return "".join(choice_parts)

    text_attr = getattr(response, "text", None)
    if isinstance(text_attr, str) and text_attr.strip():
        return text_attr

    raise LLMClientError("No text output found in LLM response")


class LLMClient:
    """
    Async client for LLM APIs with OpenAI primary and OpenRouter fallback.

    This client uses the OpenAI SDK to avoid manual HTTP handling and to better
    support organization/project keys across providers.
    """

    def __init__(
        self,
        model: str = ModelName.OPENROUTER_GPT5_MINI,
        temperature: float = 0.3,
        max_tokens: int = 1500,
        timeout: Optional[int] = 45,
        openrouter_api_key: Optional[str] = None,
        openai_api_key: Optional[str] = None,
        fallback_model: Optional[str] = ModelName.OPENAI_GPT5_MINI,
        max_retries: Optional[int] = 0,
    ):
        self.model = str(model)
        self.fallback_model = str(fallback_model or model)
        self.temperature = max(0.0, min(2.0, temperature))
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.max_retries = max(0, max_retries or 0)

        self.openrouter_api_key = openrouter_api_key or os.getenv("OPENROUTER_API_KEY")
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")

        if not self.openrouter_api_key and not self.openai_api_key:
            raise ValueError(
                "At least one API key must be provided:\n"
                "- OPENAI_API_KEY environment variable (primary, optionally with OPENAI_PROJECT)\n"
                "- OPENROUTER_API_KEY environment variable (fallback)"
            )

        self._or_client = _build_openrouter_client(self.openrouter_api_key, self.timeout, self.max_retries)
        self._oa_client = _build_openai_client(self.openai_api_key, self.timeout, self.max_retries)

        if self._oa_client:
            self.primary_provider = "openai"
            self._primary_provider = "openai"
            self._primary_client = self._oa_client
        elif self._or_client:
            self.primary_provider = "openrouter"
            self._primary_provider = "openrouter"
            self._primary_client = self._or_client
        else:
            raise ValueError("No LLM provider is available. Configure OPENAI_API_KEY or OPENROUTER_API_KEY.")

        self._fallback_provider: Optional[str] = None
        self._fallback_client: Optional[OpenAI] = None
        if self.primary_provider == "openai" and self._or_client:
            self._fallback_provider = "openrouter"
            self._fallback_client = self._or_client
        elif self.primary_provider == "openrouter" and self._oa_client:
            self._fallback_provider = "openai"
            self._fallback_client = self._oa_client

        self.has_fallback = self._fallback_client is not None

        _LOG.info(
            "Created LLM client primary=%s model=%s fallback_provider=%s",
            self.primary_provider,
            self.model,
            self._fallback_provider or "none",
        )

    def _prepare_call_kwargs(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        call_kwargs = dict(kwargs or {})

        if "temperature" in call_kwargs and call_kwargs["temperature"] is not None:
            call_kwargs["temperature"] = max(0.0, min(2.0, float(call_kwargs["temperature"])))
        elif self.temperature is not None:
            call_kwargs["temperature"] = self.temperature

        max_tokens_override = call_kwargs.pop("max_tokens", None)
        if max_tokens_override is not None:
            call_kwargs["max_output_tokens"] = max_tokens_override
        elif "max_output_tokens" not in call_kwargs and self.max_tokens is not None:
            call_kwargs["max_output_tokens"] = self.max_tokens

        if call_kwargs.get("response_format") is None:
            call_kwargs.pop("response_format", None)

        return call_kwargs

    async def complete(self, system_prompt: str, user_prompt: str, **kwargs: Any) -> str:
        inputs = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        call_kwargs = self._prepare_call_kwargs(kwargs)

        try:
            return await self._call_provider(
                provider=self._primary_provider,
                inputs=inputs,
                call_kwargs=call_kwargs,
                use_fallback_model=False,
            )
        except LLMClientError as primary_error:
            message = str(primary_error)
            hard_auth_error = any(
                token in message.lower()
                for token in ("invalid_api_key", "incorrect api key", "401", "403", "unauthorized")
            )

            if self._fallback_provider:
                _LOG.warning(
                    "Primary provider %s failed (%s). Trying fallback provider %s.",
                    self._primary_provider,
                    message,
                    self._fallback_provider,
                )
                try:
                    return await self._call_provider(
                        provider=self._fallback_provider,
                        inputs=inputs,
                        call_kwargs=call_kwargs,
                        use_fallback_model=self._fallback_provider != self._primary_provider,
                    )
                except LLMClientError as fallback_error:
                    hint = (
                        f"{fallback_error}\nHint: Set OPENAI_API_KEY (+ OPENAI_PROJECT if project key) "
                        "or OPENROUTER_API_KEY."
                    )
                    raise LLMClientError(hint) from fallback_error

            hint = (
                f"{message}\nHint: Check API keys. OPENAI_API_KEY may be missing/invalid. "
                "OPENROUTER_API_KEY is optional for fallback."
            )
            if hard_auth_error:
                _LOG.error("Authentication failure without fallback: %s", message)
            raise LLMClientError(hint) from primary_error

    async def _call_provider(
        self,
        provider: str,
        inputs: List[Dict[str, str]],
        call_kwargs: Dict[str, Any],
        use_fallback_model: bool,
    ) -> str:
        client = self._or_client if provider == "openrouter" else self._oa_client
        if client is None:
            raise LLMClientError(f"Provider {provider} is not configured")

        model_name = self.fallback_model if use_fallback_model else self.model
        model = _norm_model(model_name, provider)

        request_kwargs = dict(call_kwargs)
        force_json = bool(request_kwargs.pop("force_json", False))
        if self.timeout is not None:
            request_kwargs.setdefault("timeout", self.timeout)

        try:
            if provider == "openai":
                if force_json:
                    request_kwargs.setdefault("response_format", {"type": "json_object"})

                # OpenAI gpt-5-mini requires max_completion_tokens instead of max_tokens
                max_output_tokens = request_kwargs.pop("max_output_tokens", None)
                max_tokens = request_kwargs.pop("max_tokens", None)

                # Prioritize max_output_tokens, then max_tokens
                if max_output_tokens is not None:
                    request_kwargs["max_completion_tokens"] = max_output_tokens
                elif max_tokens is not None:
                    request_kwargs["max_completion_tokens"] = max_tokens

                # gpt-5-mini only supports temperature=1.0 (default)
                # Remove temperature parameter to use default
                if "gpt-5" in model.lower():
                    request_kwargs.pop("temperature", None)

                response = await asyncio.to_thread(
                    client.chat.completions.create,
                    model=model,
                    messages=inputs,
                    **request_kwargs,
                )
            else:
                if force_json and "response_format" not in request_kwargs:
                    request_kwargs["response_format"] = {"type": "json_object"}

                if "response_format" in request_kwargs:
                    try:
                        if "response_format" not in inspect.signature(client.responses.create).parameters:
                            request_kwargs.pop("response_format", None)
                    except Exception:
                        request_kwargs.pop("response_format", None)

                response = await asyncio.to_thread(
                    client.responses.create,
                    model=model,
                    input=inputs,
                    **request_kwargs,
                )
        except AuthenticationError as err:
            raise LLMClientError(f"{provider} authentication failed: {err}") from err
        except RateLimitError as err:
            raise LLMRateLimitError(f"{provider} rate limit exceeded: {err}") from err
        except APITimeoutError as err:
            raise LLMTimeoutError(f"{provider} request timed out: {err}") from err
        except (APIStatusError, APIConnectionError, BadRequestError) as err:
            raise LLMAPIError(f"{provider} API error: {err}") from err
        except LLMClientError:
            raise
        except Exception as err:
            raise LLMClientError(f"{provider} unexpected error: {err}") from err

        self._log_usage(provider, response)
        return _response_to_text(response)

    def _log_usage(self, provider: str, response: Any) -> None:
        usage = getattr(response, "usage", None)
        if not usage:
            return

        usage_dict: Dict[str, Any] = {}
        if isinstance(usage, dict):
            usage_dict = usage
        else:
            for key in ("input_tokens", "output_tokens", "total_tokens", "prompt_tokens", "completion_tokens"):
                value = getattr(usage, key, None)
                if value is not None:
                    usage_dict[key] = value

        if usage_dict:
            summary = ", ".join(f"{key}={usage_dict[key]}" for key in sorted(usage_dict))
            _LOG.debug("%s token usage: %s", provider, summary)

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        call_kwargs: Dict[str, Any] = {}
        if temperature is not None:
            call_kwargs["temperature"] = temperature
        if max_tokens is not None:
            call_kwargs["max_tokens"] = max_tokens
        if response_format is not None:
            _LOG.debug("complete_json ignoring explicit response_format; force_json manages provider formatting")
        call_kwargs["force_json"] = True

        response_text = await self.complete(system_prompt, user_prompt, **call_kwargs)

        try:
            return json.loads(response_text)
        except json.JSONDecodeError as exc:
            raise LLMClientError(f"LLM returned invalid JSON: {exc}\nResponse: {response_text}") from exc

    async def complete_batch(
        self,
        prompts: List[tuple[str, str]],
        response_format: Optional[Dict[str, Any]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> List[str]:
        tasks = []
        for sys_prompt, user_prompt in prompts:
            kwargs: Dict[str, Any] = {}
            if response_format is not None:
                kwargs["response_format"] = response_format
            if temperature is not None:
                kwargs["temperature"] = temperature
            if max_tokens is not None:
                kwargs["max_tokens"] = max_tokens
            tasks.append(self.complete(system_prompt=sys_prompt, user_prompt=user_prompt, **kwargs))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        responses: List[str] = []
        for index, result in enumerate(results):
            if isinstance(result, Exception):
                _LOG.error("Batch request %s failed: %s", index, result)
                raise result
            responses.append(result)

        return responses

    def update_config(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[int] = None,
    ) -> None:
        if model is not None:
            self.model = model
            _LOG.info("Updated model to %s", model)

        if temperature is not None:
            self.temperature = max(0.0, min(2.0, temperature))
            _LOG.info("Updated temperature to %s", self.temperature)

        if max_tokens is not None:
            self.max_tokens = max_tokens
            _LOG.info("Updated max_tokens to %s", max_tokens)

        if timeout is not None:
            self.timeout = timeout
            _LOG.info("Updated timeout to %s", timeout)

    async def health_check(self) -> Dict[str, Any]:
        status: Dict[str, Any] = {
            "openrouter": {"available": False, "error": None},
            "openai": {"available": False, "error": None},
            "openrouter_available": False,
            "openai_available": False,
        }

        inputs = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Reply with the word OK."},
        ]
        call_kwargs = {"max_output_tokens": 5, "temperature": 0.0}

        if self._or_client:
            try:
                await self._call_provider(
                    provider="openrouter",
                    inputs=inputs,
                    call_kwargs=call_kwargs,
                    use_fallback_model=self._primary_provider != "openrouter",
                )
                status["openrouter"]["available"] = True
                status["openrouter_available"] = True
                _LOG.info("OpenRouter health check passed")
            except Exception as err:
                status["openrouter"]["error"] = str(err)
                _LOG.error("OpenRouter health check failed: %s", err)

        if self._oa_client:
            try:
                await self._call_provider(
                    provider="openai",
                    inputs=inputs,
                    call_kwargs=call_kwargs,
                    use_fallback_model=self._primary_provider != "openai",
                )
                status["openai"]["available"] = True
                status["openai_available"] = True
                _LOG.info("OpenAI health check passed")
            except Exception as err:
                status["openai"]["error"] = str(err)
                _LOG.error("OpenAI health check failed: %s", err)

        return status

    def __repr__(self) -> str:
        return (
            "LLMClient(\n"
            f"  primary={self.primary_provider}, model={self.model}\n"
            f"  fallback={'yes' if self.has_fallback else 'no'}, fallback_provider={self._fallback_provider or 'none'}\n"
            f"  temperature={self.temperature}, max_tokens={self.max_tokens}, timeout={self.timeout}\n"
            ")"
        )
