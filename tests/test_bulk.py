import asyncio

from mailroom.bulk import send_all
from mailroom.errors import SendError
from mailroom.plan import PlannedEmail


def emails(count: int) -> list[PlannedEmail]:
    return [PlannedEmail(to=f"p{n}@example.com", group="learners", subject="Hi", text="x") for n in range(count)]


def test_results_keep_the_plans_order() -> None:
    async def later_first(email: PlannedEmail) -> str:
        await asyncio.sleep(0.001 * (12 - int(email.to[1:].split("@")[0])))
        return email.to

    results = asyncio.run(send_all(emails(12), later_first, at_once=5))
    assert [r.id for r in results] == [e.to for e in emails(12)]


def test_never_more_than_5_run_at_once() -> None:
    running = 0
    most = 0

    async def count(email: PlannedEmail) -> str:
        nonlocal running, most
        running += 1
        most = max(most, running)
        await asyncio.sleep(0.001)
        running -= 1
        return email.to

    asyncio.run(send_all(emails(24), count, at_once=5))
    assert most == 5


def test_one_failure_does_not_stop_the_others() -> None:
    async def second_fails(email: PlannedEmail) -> str:
        if email.to == "p1@example.com":
            raise SendError("refused", 422)
        return "ok"

    results = asyncio.run(send_all(emails(3), second_fails))
    assert [r.status for r in results] == ["sent", "failed", "sent"]
