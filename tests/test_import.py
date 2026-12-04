from datetime import date

from mailroom.reader import read_results

SIGNUPS = "data/new-signups.csv"


def test_model_accepts_maria_sara_tom_and_ines() -> None:
    accepted = [r.name for r in read_results(SIGNUPS) if not r.problems]
    assert accepted == ["Maria", "Sara", "Tom", "Ines"]


def test_model_rejects_omar_lena_kofi_and_hana_with_the_field() -> None:
    rejected = {r.name: [p.field for p in r.problems] for r in read_results(SIGNUPS) if r.problems}
    assert rejected == {"Omar": ["email"], "Lena": ["group"], "Kofi": ["joined_on"], "Hana": ["consent"]}


def test_with_our_rules_only_maria_and_ines_are_accepted() -> None:
    results = read_results(SIGNUPS, date(2026, 11, 20))
    assert [r.name for r in results if not r.problems] == ["Maria", "Ines"]


def test_an_address_outside_example_com_is_rejected() -> None:
    results = read_results(SIGNUPS, date(2026, 11, 20))
    assert [p.field for r in results if r.name == "Sara" for p in r.problems] == ["email"]


def test_joining_after_the_run_date_is_rejected() -> None:
    results = read_results(SIGNUPS, date(2026, 11, 20))
    assert [p.field for r in results if r.name == "Tom" for p in r.problems] == ["joined_on"]
