"""Retry only what can succeed later, and make every retry safe."""

import asyncio
import hashlib
from collections.abc import Awaitable, Callable

from mailroom.errors import SendError

MAX_TRIES = 3
FIRST_WAIT = 1.0  # seconds; doubles each time

OnRetry = Callable[[int, float, SendError], None]


def idempotency_key(issue: str, recipient: str) -> str:
    """The same issue to the same person is the same email, however often we try."""
    return hashlib.sha256(f"{issue}:{recipient.lower()}".encode("utf-8")).hexdigest()


def can_succeed_later(error: SendError) -> bool:
    return error.status is None or error.status == 429 or error.status >= 500


async def with_retry[T](
    attempt: Callable[[], Awaitable[T]],
    on_retry: OnRetry | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> T:
    for number in range(1, MAX_TRIES):
        try:
            return await attempt()
        except SendError as error:
            if not can_succeed_later(error):
                raise
            wait = FIRST_WAIT * 2 ** (number - 1)
            if on_retry:
                on_retry(number + 1, wait, error)
            await sleep(wait)
    return await attempt()
