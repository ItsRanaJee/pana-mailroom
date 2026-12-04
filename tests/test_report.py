import asyncio
from datetime import date
from pathlib import Path

from mailroom.bulk import send_all
from mailroom.errors import SendError
from mailroom.issue import Issue
from mailroom.plan import PlannedEmail, build_plan
from mailroom.reader import load_subscribers
from mailroom.report import failures, read_results_file, sent_by_group, write_results


def send(tmp_path: Path, fail: str = "") -> list:
    subscribers, _ = load_subscribers("data/subscribers.csv")
    plan = build_plan(Issue.from_file("issues/issue-01.md"), "issue-01", subscribers, date(2026, 12, 7))

    async def send_one(email: PlannedEmail) -> str:
        if email.to == fail:
            raise SendError("refused", 422)
        return "id"

    write_results(asyncio.run(send_all(plan.emails, send_one, at_once=5)), str(tmp_path))
    return read_results_file(str(tmp_path))


def test_after_a_send_to_all_24_each_group_got_8(tmp_path: Path) -> None:
    results = send(tmp_path)
    assert sent_by_group(results) == {"learners": 8, "builders": 8, "leaders": 8}
    assert failures(results) == []


def test_a_failure_is_listed_and_not_counted(tmp_path: Path) -> None:
    results = send(tmp_path, fail="ayesha.khan@example.com")
    assert sent_by_group(results)["learners"] == 7
    assert failures(results) == ["failed: ayesha.khan@example.com: refused"]
