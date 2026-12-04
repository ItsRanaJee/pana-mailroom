import json
from pathlib import Path

import pytest

from mailroom.cli import main


def run(*argv: str) -> int:
    with pytest.raises(SystemExit) as stop:
        main(list(argv))
    assert isinstance(stop.value.code, int)
    return stop.value.code


def dry_run(folder: Path, issue: str = "issues/issue-01.md") -> int:
    return run("send", issue, "--dry-run", "--run-date", "2026-12-07", "--outbox", str(folder))


def load(folder: Path) -> dict:
    return json.loads((folder / "plan.json").read_text(encoding="utf-8"))


def test_dry_run_plans_one_email_per_subscriber(tmp_path: Path) -> None:
    assert dry_run(tmp_path) == 0
    assert len(load(tmp_path)["emails"]) == 24


def test_first_email_greets_ayesha_with_nothing_left_unfilled(tmp_path: Path) -> None:
    dry_run(tmp_path)
    plan = load(tmp_path)
    first = plan["emails"][0]
    assert first["to"] == "ayesha.khan@example.com"
    assert "Hi Ayesha" in first["text"]
    assert "{{" not in first["text"]
    assert plan["run_date"] == "2026-12-07"


def test_an_issue_that_fails_the_check_writes_no_plan(tmp_path: Path) -> None:
    bad = tmp_path / "bad.md"
    bad.write_text("Subject: Hello\n", encoding="utf-8")
    assert dry_run(tmp_path / "out", str(bad)) == 1
    assert not (tmp_path / "out" / "plan.json").exists()


def test_an_edited_plan_with_a_long_subject_is_caught(tmp_path: Path) -> None:
    dry_run(tmp_path)
    plan = load(tmp_path)
    plan["emails"][0]["subject"] = "x" * 60
    (tmp_path / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    assert run("send", "--from-plan", "--dry-run", "--outbox", str(tmp_path)) == 1
