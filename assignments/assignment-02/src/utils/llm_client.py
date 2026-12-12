import logging
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal, Sequence, TypeVar

from dotenv import load_dotenv
from openai import APIError, OpenAI
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel, ValidationError


OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
MAX_RETRIES = 3
_RETRY_BACKOFF_SECONDS = 0.5
_LOGGER = logging.getLogger("interview_coach.llm")

ModelT = TypeVar("ModelT", bound=BaseModel)


@dataclass(frozen=True)
class UsageMetrics:
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    cost_usd: float | None
    cost_source: Literal["openrouter", "estimated", "unavailable"]


@dataclass
class UsageCostAccumulator:
    total_usd: float = 0.0
    calls: int = 0
    has_estimated_cost: bool = False
    has_unavailable_cost: bool = False

    def add(self, metrics: UsageMetrics) -> None:
        self.calls += 1
        if metrics.cost_usd is None or metrics.cost_source == "unavailable":
            self.has_unavailable_cost = True
            return
        self.total_usd += metrics.cost_usd
        if metrics.cost_source == "estimated":
            self.has_estimated_cost = True

    def summary(
        self,
    ) -> tuple[float | None, Literal["openrouter", "estimated", "unavailable"]]:
        if self.calls == 0 or self.has_unavailable_cost:
            return None, "unavailable"
        if self.has_estimated_cost:
            return self.total_usd, "estimated"
        return self.total_usd, "openrouter"


class LLMConfigurationError(ValueError):
    """Raised when required OpenRouter configuration is missing or invalid."""


class StructuredOutputError(RuntimeError):
    """Raised when the provider does not return the requested parsed result."""


def _configured_rate(name: str) -> float | None:
    raw_value = os.getenv(name)
    if raw_value is None or not raw_value.strip():
        return None

    try:
        rate = float(raw_value)
    except ValueError:
        raise LLMConfigurationError(
            f"{name} must be a non-negative USD-per-million-token value."
        ) from None

    if not math.isfinite(rate) or rate < 0:
        raise LLMConfigurationError(
            f"{name} must be a non-negative USD-per-million-token value."
        )
    return rate


def _field(value: object, name: str) -> object | None:
    if isinstance(value, dict):
        return value.get(name)

    field_value = getattr(value, name, None)
    if field_value is not None:
        return field_value

    extra_fields = getattr(value, "model_extra", None)
    if isinstance(extra_fields, dict):
        return extra_fields.get(name)
    return None


def _token_count(value: object | None) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def _cost_value(value: object | None) -> float | None:
    if value is None:
        return None
    try:
        cost = float(value)
    except (TypeError, ValueError):
        return None
    if math.isfinite(cost) and cost >= 0:
        return cost
    return None


def _usage_metrics(
    response: object,
    input_rate: float | None,
    output_rate: float | None,
) -> UsageMetrics:
    usage = _field(response, "usage")
    prompt_tokens = _token_count(_field(usage, "prompt_tokens"))
    completion_tokens = _token_count(_field(usage, "completion_tokens"))
    total_tokens = _token_count(_field(usage, "total_tokens"))

    if (
        total_tokens is None
        and prompt_tokens is not None
        and completion_tokens is not None
    ):
        total_tokens = prompt_tokens + completion_tokens

    cost_usd = _cost_value(_field(usage, "cost"))
    if cost_usd is not None:
        cost_source: Literal["openrouter", "estimated", "unavailable"] = "openrouter"
    elif (
        prompt_tokens is not None
        and completion_tokens is not None
        and input_rate is not None
        and output_rate is not None
    ):
        cost_usd = (
            prompt_tokens * input_rate + completion_tokens * output_rate
        ) / 1_000_000
        cost_source = "estimated"
    else:
        cost_source = "unavailable"

    return UsageMetrics(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        cost_usd=cost_usd,
        cost_source=cost_source,
    )


def _log_usage(metrics: UsageMetrics, operation: str = "llm") -> None:
    if _LOGGER.isEnabledFor(logging.DEBUG):
        _LOGGER.debug(
            "%s_usage prompt_tokens=%s completion_tokens=%s total_tokens=%s "
            "cost_usd=%s cost_source=%s",
            operation,
            metrics.prompt_tokens,
            metrics.completion_tokens,
            metrics.total_tokens,
            metrics.cost_usd,
            metrics.cost_source,
        )


def log_usage_metrics(
    response: object,
    operation: str = "llm",
) -> UsageMetrics:
    """Log and return token/cost metrics for an OpenRouter response."""
    metrics = _usage_metrics(
        response,
        _configured_rate("OPENROUTER_INPUT_USD_PER_MILLION"),
        _configured_rate("OPENROUTER_OUTPUT_USD_PER_MILLION"),
    )
    _log_usage(metrics, operation)
    return metrics


def create_openrouter_client() -> OpenAI:
    """Create the configured OpenRouter-compatible OpenAI client."""
    dotenv_path = Path(__file__).resolve().parents[2] / ".env"
    load_dotenv(dotenv_path=dotenv_path, override=False)

    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise LLMConfigurationError("OPENROUTER_API_KEY is not configured.")

    return OpenAI(
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        max_retries=0,
    )


def call_structured(
    messages: Sequence[ChatCompletionMessageParam],
    response_model: type[ModelT],
    model: str,
    log_validation_errors: bool = False,
    usage_callback: Callable[[UsageMetrics], None] | None = None,
) -> ModelT:
    """Request and validate a JSON-Schema-constrained Pydantic response.

    OpenAI SDK retries are disabled so the total number of API attempts is
    bounded here to one initial attempt plus ``MAX_RETRIES`` retries.
    Validation details are logged only when explicitly requested because
    Pydantic errors can include values from the input documents.
    """
    if not isinstance(response_model, type) or not issubclass(
        response_model, BaseModel
    ):
        raise TypeError("response_model must be a Pydantic BaseModel class.")
    if not model.strip():
        raise ValueError("model must be a non-empty model name.")

    client = create_openrouter_client()

    for attempt in range(MAX_RETRIES + 1):
        try:
            response = client.beta.chat.completions.parse(
                model=model,
                messages=list(messages),
                response_format=response_model,
            )
            if not response.choices:
                raise StructuredOutputError(
                    "OpenRouter returned no structured response."
                )

            message = response.choices[0].message
            if message.refusal:
                raise StructuredOutputError(
                    "OpenRouter refused the structured-output request."
                )

            parsed = message.parsed
            if not isinstance(parsed, response_model):
                raise StructuredOutputError(
                    "OpenRouter did not return a valid structured response."
                )

            metrics = log_usage_metrics(response)
            if usage_callback is not None:
                usage_callback(metrics)
            return parsed
        except (APIError, ValidationError) as error:
            _LOGGER.debug(
                "llm_request_retry=%d/%d failure_type=%s",
                attempt + 1,
                MAX_RETRIES,
                type(error).__name__,
            )
            validation_error = (
                error
                if isinstance(error, ValidationError)
                else error.__cause__
            )
            if (
                log_validation_errors
                and isinstance(validation_error, ValidationError)
            ):
                _LOGGER.debug(
                    "llm_validation_error=%s",
                    str(validation_error),
                )
            if usage_callback is not None:
                response_body = getattr(error, "body", None)
                usage = _field(response_body, "usage")
                if usage is not None:
                    usage_callback(
                        log_usage_metrics(
                            response_body,
                            operation="llm_retry",
                        )
                    )
                else:
                    usage_callback(
                        UsageMetrics(
                            prompt_tokens=None,
                            completion_tokens=None,
                            total_tokens=None,
                            cost_usd=None,
                            cost_source="unavailable",
                        )
                    )
            if attempt == MAX_RETRIES:
                raise
            time.sleep(_RETRY_BACKOFF_SECONDS * (2**attempt))

    raise RuntimeError("Structured LLM request ended unexpectedly.")
