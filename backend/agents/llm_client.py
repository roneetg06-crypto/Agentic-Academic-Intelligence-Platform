import json
import logging
import time
from typing import Any, TypeVar

from groq import (
    APITimeoutError,
    APIStatusError,
    Groq,
    InternalServerError,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from api.core.config import get_settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Raised when the LLM provider fails after retries."""


class LLMValidationError(LLMError):
    """Raised when the LLM output fails structured schema validation."""


def _is_retryable_error(exc: BaseException) -> bool:
    if isinstance(exc, (RateLimitError, APITimeoutError, InternalServerError)):
        return True
    if isinstance(exc, APIStatusError):
        return exc.status_code == 429 or exc.status_code >= 500
    return False


def _normalize_groq_base_url(url: str | None) -> str:
    cleaned = (url or "https://api.groq.com").strip().rstrip("/")
    if cleaned.endswith("/openai/v1"):
        cleaned = cleaned[: -len("/openai/v1")]
    return cleaned


class GroqClient:
    """Reusable Groq LLM client with retries, timeouts, and structured output."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        settings = get_settings()
        self.model = (model or settings.GROQ_MODEL).strip()
        self.base_url = _normalize_groq_base_url(base_url or settings.GROQ_BASE_URL)
        self.timeout = timeout
        self._client = Groq(
            api_key=(api_key or settings.GROQ_API_KEY).strip(),
            base_url=self.base_url,
            timeout=self.timeout,
        )

    def _call_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        response_format: dict[str, Any] | None = None,
    ) -> str:
        @retry(
            reraise=True,
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            retry=retry_if_exception(_is_retryable_error),
        )
        def _invoke() -> Any:
            kwargs: dict[str, Any] = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
            }
            if response_format is not None:
                kwargs["response_format"] = response_format
            return self._client.chat.completions.create(**kwargs)

        start = time.perf_counter()
        try:
            response = _invoke()
        except Exception as exc:
            latency_ms = (time.perf_counter() - start) * 1000
            logger.error(
                "Groq request failed after %.1f ms: %s",
                latency_ms,
                type(exc).__name__,
            )
            raise LLMError(f"Groq request failed: {exc}") from exc

        latency_ms = (time.perf_counter() - start) * 1000
        usage = getattr(response, "usage", None)
        prompt_tokens = getattr(usage, "prompt_tokens", None)
        completion_tokens = getattr(usage, "completion_tokens", None)
        total_tokens = getattr(usage, "total_tokens", None)
        logger.info(
            "Groq request completed in %.1f ms (model=%s, prompt_tokens=%s, completion_tokens=%s, total_tokens=%s)",
            latency_ms,
            self.model,
            prompt_tokens,
            completion_tokens,
            total_tokens,
        )

        content = response.choices[0].message.content
        if content is None:
            raise LLMError("Groq returned empty message content.")
        return content

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.2) -> str:
        """Send a chat completion request and return the text response."""
        return self._call_completion(messages=messages, temperature=temperature)

    def structured_chat(
        self,
        messages: list[dict[str, str]],
        response_model: type[T],
        temperature: float = 0.2,
    ) -> T:
        """Send a chat request expecting JSON matching `response_model`."""
        schema_json = json.dumps(response_model.model_json_schema(), indent=2)
        schema_instruction = (
            "You must respond with valid JSON only that conforms to this JSON Schema:\n"
            f"{schema_json}"
        )

        augmented_messages = [
            {"role": "system", "content": schema_instruction},
            *messages,
        ]

        raw_output = self._call_completion(
            messages=augmented_messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )

        try:
            return response_model.model_validate_json(raw_output)
        except ValidationError as first_err:
            logger.warning(
                "Structured output validation failed (%s); attempting repair.",
                type(first_err).__name__,
            )
            repair_messages = [
                *augmented_messages,
                {"role": "assistant", "content": raw_output},
                {
                    "role": "user",
                    "content": (
                        "Your previous JSON failed schema validation with this error:\n"
                        f"{first_err}\n"
                        "Return ONLY corrected valid JSON matching the schema."
                    ),
                },
            ]
            repaired_output = self._call_completion(
                messages=repair_messages,
                temperature=0.0,
                response_format={"type": "json_object"},
            )
            try:
                return response_model.model_validate_json(repaired_output)
            except ValidationError as second_err:
                raise LLMValidationError(
                    f"Structured output failed validation after repair: {second_err}"
                ) from second_err
