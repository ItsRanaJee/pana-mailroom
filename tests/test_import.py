from mailroom.reader import read_results

SIGNUPS = "data/new-signups.csv"


def test_model_accepts_maria_sara_tom_and_ines() -> None:
    accepted = [r.name for r in read_results(SIGNUPS) if not r.problems]
    assert accepted == ["Maria", "Sara", "Tom", "Ines"]


def test_model_rejects_omar_lena_kofi_and_hana_with_the_field() -> None:
    rejected = {r.name: [p.field for p in r.problems] for r in read_results(SIGNUPS) if r.problems}
    assert rejected == {"Omar": ["email"], "Lena": ["group"], "Kofi": ["joined_on"], "Hana": ["consent"]}
