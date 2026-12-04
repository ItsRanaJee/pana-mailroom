import asyncio

import pytest

from mailroom.errors import SendError
from mailroom.retry import idempotency_key, with_retry


def run(errors: list[SendError]) -> tuple[str, int, list[float]]:
    """Fail with each error in turn, then succeed."""
    calls = 0
    waits: list[float] = []

    async def attempt() -> str:
        nonlocal calls
        calls += 1
        if calls <= len(errors):
            raise errors[calls - 1]
        return "id"

    async def sleep(seconds: float) -> None:
        waits.append(seconds)

    return asyncio.run(with_retry(attempt, sleep=sleep)), calls, waits


@pytest.mark.parametrize("status", [None, 429, 500, 503])
def test_retries_what_can_succeed_later(status: int | None) -> None:
    assert run([SendError("x", status)]) == ("id", 2, [1.0])


@pytest.mark.parametrize("status", [400, 401, 404, 409, 422])
def test_never_retries_a_4xx(status: int) -> None:
    with pytest.raises(SendError):
        run([SendError("x", status)])


def test_gives_up_after_3_tries_with_growing_waits() -> None:
    calls = 0
    waits: list[float] = []

    async def attempt() -> str:
        nonlocal calls
        calls += 1
        raise SendError("down")

    async def sleep(seconds: float) -> None:
        waits.append(seconds)

    with pytest.raises(SendError):
        asyncio.run(with_retry(attempt, sleep=sleep))
    assert (calls, waits) == (3, [1.0, 2.0])


def test_the_key_depends_on_the_issue_and_the_recipient() -> None:
    key = idempotency_key("issue-01", "a@example.com")
    assert key == idempotency_key("issue-01", "A@example.com")
    assert key != idempotency_key("issue-02", "a@example.com")
    assert key != idempotency_key("issue-01", "b@example.com")
