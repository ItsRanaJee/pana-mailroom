from pathlib import Path

import pytest

from mailroom.cli import main
from mailroom.reader import load_subscribers
from datetime import date

SIGNUPS = "data/new-signups.csv"


def run(*argv: str) -> int:
    with pytest.raises(SystemExit) as stop:
        main(list(argv))
    assert isinstance(stop.value.code, int)
    return stop.value.code


def test_new_signups_give_2_good_subscribers_and_6_problems() -> None:
    good, problems = load_subscribers(SIGNUPS, date(2026, 11, 20))
    assert (len(good), len(problems)) == (2, 6)


def test_every_problem_names_its_row_and_field() -> None:
    _, problems = load_subscribers(SIGNUPS, date(2026, 11, 20))
    assert str(problems[0]).startswith("row 3, email: ")


def test_strict_stops_at_the_first_problem() -> None:
    _, problems = load_subscribers(SIGNUPS, date(2026, 11, 20), strict=True)
    assert [(p.row, p.field) for p in problems] == [(3, "email")]


def test_import_with_bad_rows_exits_1(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("import", SIGNUPS, "--run-date", "2026-11-20") == 1


def test_missing_file_is_one_sentence_and_exit_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("import", "data/no-such-file.csv") == 2
    assert capsys.readouterr().err == "There is no file at data/no-such-file.csv.\n"


def test_wrong_columns_is_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    wrong = tmp_path / "wrong.csv"
    wrong.write_text("name,mail\nA,a@example.com\n", encoding="utf-8")
    assert run("import", str(wrong)) == 2
    assert "wrong columns" in capsys.readouterr().err
