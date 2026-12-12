import asyncio
import logging
import math
import random

from collections.abc import Awaitable, Callable
from typing import TypeVar

from openai import APIStatusError, APIConnectionError


logger = logging.getLogger(__name__)

T = TypeVar("T")


def is_retryable(exc: Exception) -> bool:

    if isinstance(exc, APIStatusError):
        return (
                exc.status_code == 429
                or 500 <= exc.status_code < 600
        )

    return isinstance(
        exc,
        (APIConnectionError, TimeoutError),
    )


def get_retry_after(
        exc: Exception,
) -> float | None:

    if not isinstance(exc, APIStatusError):
        return None

    value = exc.response.headers.get("retry-after")

    if value is None:
        return None

    try:
        delay = float(value)

        if math.isfinite(delay) and delay >= 0:
            return delay

        return None

    except ValueError:
        return None


async def execute_with_retry(
        operation: Callable[[], Awaitable[T]],
        max_retries: int,
        base_delay: float,
        max_delay: float,
) -> tuple[T, int]:

    for attempt in range(max_retries + 1):

        try:
            result = await operation()

            return result, attempt

        except Exception as exc:

            if (
                    not is_retryable(exc)
                    or attempt >= max_retries
            ):
                raise

            retry_after = get_retry_after(exc)

            if retry_after is not None:

                # Do not retry earlier than requested
                # by the provider.
                if retry_after > max_delay:
                    raise

                delay = retry_after

            else:
                delay = min(
                    max_delay,
                    base_delay * (2 ** attempt)
                    + random.uniform(0, 0.5),
                    )

            logger.warning(
                "LLM retry %s/%s: error=%s, "
                "http_status=%s, delay=%.2fs",
                attempt + 1,
                max_retries,
                type(exc).__name__,
                getattr(exc, "status_code", None),
                delay,
                )

            await asyncio.sleep(delay)

    raise RuntimeError("Unexpected retry state")