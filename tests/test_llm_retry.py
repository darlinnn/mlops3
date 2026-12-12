import asyncio

from unittest.mock import AsyncMock

import httpx
import pytest

from openai import APIStatusError

from app.llm.retry import (
    execute_with_retry,
    get_retry_after,
    is_retryable,
)


def make_error(status_code, headers=None):

    request = httpx.Request(
        "POST",
        "https://example.com/v1/chat/completions",
    )

    response = httpx.Response(
        status_code=status_code,
        request=request,
        headers=headers,
    )

    return APIStatusError(
        "Test provider error",
        response=response,
        body=None,
    )


@pytest.mark.parametrize(
    "status_code,expected",
    [
        (429, True),
        (500, True),
        (502, True),
        (503, True),
        (400, False),
        (401, False),
        (403, False),
        (404, False),
    ],
)
def test_retryable_errors(status_code, expected):

    assert (
            is_retryable(make_error(status_code))
            == expected
    )


def test_retry_after_header():

    error = make_error(
        429,
        {"retry-after": "5.5"},
    )

    assert get_retry_after(error) == 5.5


def test_retry_success(monkeypatch):

    sleep = AsyncMock()

    monkeypatch.setattr(
        "app.llm.retry.asyncio.sleep",
        sleep,
    )

    operation = AsyncMock(
        side_effect=[
            make_error(
                429,
                {"retry-after": "5"},
            ),
            "success",
        ]
    )

    result, retries = asyncio.run(
        execute_with_retry(
            operation=operation,
            max_retries=2,
            base_delay=1,
            max_delay=60,
        )
    )

    assert result == "success"
    assert retries == 1
    assert operation.await_count == 2

    sleep.assert_awaited_once_with(5.0)


def test_non_retryable_error(monkeypatch):

    sleep = AsyncMock()

    monkeypatch.setattr(
        "app.llm.retry.asyncio.sleep",
        sleep,
    )

    operation = AsyncMock(
        side_effect=make_error(400)
    )

    with pytest.raises(APIStatusError):
        asyncio.run(
            execute_with_retry(
                operation=operation,
                max_retries=2,
                base_delay=1,
                max_delay=60,
            )
        )

    assert operation.await_count == 1
    sleep.assert_not_called()


def test_retry_limit(monkeypatch):

    sleep = AsyncMock()

    monkeypatch.setattr(
        "app.llm.retry.asyncio.sleep",
        sleep,
    )

    operation = AsyncMock(
        side_effect=make_error(503)
    )

    with pytest.raises(APIStatusError):
        asyncio.run(
            execute_with_retry(
                operation=operation,
                max_retries=2,
                base_delay=1,
                max_delay=60,
            )
        )

    assert operation.await_count == 3
    assert sleep.await_count == 2


def test_retry_after_exceeds_limit(monkeypatch):

    sleep = AsyncMock()

    monkeypatch.setattr(
        "app.llm.retry.asyncio.sleep",
        sleep,
    )

    operation = AsyncMock(
        side_effect=make_error(
            429,
            {"retry-after": "120"},
        )
    )

    with pytest.raises(APIStatusError):
        asyncio.run(
            execute_with_retry(
                operation=operation,
                max_retries=2,
                base_delay=1,
                max_delay=60,
            )
        )

    assert operation.await_count == 1
    sleep.assert_not_called()