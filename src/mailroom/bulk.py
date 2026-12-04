"""Sending a whole plan: many requests at once, never more than the limit."""

import asyncio
from collections.abc import Awaitable, Callable

from pydantic import BaseModel

from mailroom.errors import SendError
from mailroom.plan import PlannedEmail


class SendResult(BaseModel):
    to: str
    group: str
    id: str | None
    status: str  # "sent" or "failed"
    error: str | None = None


SendOne = Callable[[PlannedEmail], Awaitable[str]]


async def send_all(emails: list[PlannedEmail], send_one: SendOne, at_once: int = 1, latency: float = 0) -> list[SendResult]:
    """Results come back in the plan's order. One failure does not stop the rest."""
    limit = asyncio.Semaphore(at_once)

    async def send(email: PlannedEmail) -> SendResult:
        async with limit:
            await asyncio.sleep(latency)  # stands in for the internet
            try:
                email_id = await send_one(email)
            except SendError as error:
                return SendResult(to=email.to, group=email.group, id=None, status="failed", error=str(error))
            return SendResult(to=email.to, group=email.group, id=email_id, status="sent")

    return await asyncio.gather(*(send(email) for email in emails))
