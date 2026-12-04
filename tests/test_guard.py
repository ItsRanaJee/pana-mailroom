import io
import json
from pathlib import Path

import pytest

from mailroom.cli import main
from mailroom.guard import check_call


def call(tool: str, **tool_input: object) -> str:
    return json.dumps({"tool_name": tool, "tool_input": tool_input})


def guard(monkeypatch: pytest.MonkeyPatch, raw: str) -> int:
    monkeypatch.setattr("sys.stdin", io.StringIO(raw))
    with pytest.raises(SystemExit) as stop:
        main(["guard"])
    assert isinstance(stop.value.code, int)
    return stop.value.code


def test_an_outside_address_exits_2_with_a_reason(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert guard(monkeypatch, call("mcp__resend__send-email", to=["sara.ali@example.net"])) == 2
    assert "sara.ali@example.net" in capsys.readouterr().err


def test_a_practice_address_exits_0(monkeypatch: pytest.MonkeyPatch) -> None:
    assert guard(monkeypatch, call("mcp__resend__send-email", to="delivered@resend.dev")) == 0


def test_another_tool_exits_0(monkeypatch: pytest.MonkeyPatch) -> None:
    assert guard(monkeypatch, call("mcp__resend__list-emails")) == 0


@pytest.mark.parametrize("field", ["cc", "bcc"])
def test_cc_and_bcc_are_checked_too(field: str) -> None:
    raw = call("send-email", to="a@example.com", **{field: ["x@example.net"]})
    assert len(check_call(raw)) == 1


def test_every_email_in_a_batch_is_checked() -> None:
    raw = call("mcp__resend__send-batch-emails", emails=[{"to": "a@example.com"}, {"to": "b@example.net"}])
    assert len(check_call(raw)) == 1


def test_a_named_address_is_read() -> None:
    assert check_call(call("send-email", to="Sara <sara@example.com>")) == []


@pytest.mark.parametrize("raw", ["not json", "{}", call("send-email"), call("send-batch-emails", emails=[])])
def test_what_cannot_be_checked_is_refused(raw: str) -> None:
    assert check_call(raw) != []


def test_subscribers_option_reads_another_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    other = tmp_path / "leads.csv"
    other.write_text(
        "first_name,last_name,email,group,joined_on,consent\nA,B,a@example.com,learners,2026-01-01,form\n",
        encoding="utf-8",
    )
    with pytest.raises(SystemExit) as stop:
        main(["subscribers", "--subscribers", str(other), "--run-date", "2026-11-20"])
    assert stop.value.code == 0
    assert "Total: 1" in capsys.readouterr().out
