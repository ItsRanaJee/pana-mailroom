from mailroom.checks import check_subject
from mailroom.issue import Issue


def make_issue(subject_line: str) -> Issue:
    return Issue(subject_line + "\nPreview: A short preview.\n\nHi {{first_name}},\n")


def test_short_subject_has_no_problems() -> None:
    subject = "The Steep Club opens Monday"
    assert len(subject) == 27
    assert check_subject(make_issue("Subject: " + subject)) == []


def test_subject_of_exactly_50_characters_has_no_problems() -> None:
    subject = "Your Steep Club box ships on Monday with new teas."
    assert len(subject) == 50
    assert check_subject(make_issue("Subject: " + subject)) == []


def test_subject_of_51_characters_is_too_long() -> None:
    subject = "Your Steep Club box ships on Monday with fresh teas"
    assert len(subject) == 51
    assert check_subject(make_issue("Subject: " + subject)) == [
        "Subject is 51 characters; the limit is 50."
    ]


def test_empty_subject_is_one_problem() -> None:
    assert check_subject(make_issue("Subject:")) == ["Subject is empty."]


def test_subject_of_only_spaces_is_empty() -> None:
    assert check_subject(make_issue("Subject:     ")) == ["Subject is empty."]


def test_missing_subject_line_is_one_problem() -> None:
    issue = "Preview: A short preview.\n\nHi {{first_name}},\n"
    assert check_subject(Issue(issue)) == ["Subject line is missing."]


def test_issue_01_subject_has_no_problems() -> None:
    assert check_subject(Issue.from_file("issues/issue-01.md")) == []


# Length means what Python's len() counts: the thumb and its skin tone are two.
EMOJI = "\U0001F44D\U0001F3FD"


def test_emoji_subject_counts_what_len_counts() -> None:
    assert len(EMOJI + " Thanks for joining") == 21
    assert check_subject(make_issue("Subject: " + EMOJI + " Thanks for joining")) == []


def test_emoji_counts_as_two_characters_against_the_limit() -> None:
    subject = "x" * 49 + EMOJI  # a reader sees 50, len() counts 51
    assert check_subject(make_issue("Subject: " + subject)) == [
        "Subject is 51 characters; the limit is 50."
    ]
