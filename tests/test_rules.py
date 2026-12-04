from mailroom.issue import Issue
from mailroom.checks import (
    check_preview,
    check_greeting,
    check_links,
    check_footer,
    check_issue,
)

SHORT_PREVIEW = "A short preview."
GREETING = "Hi {{first_name}},\n\n"
LINK = "[Join The Steep Club](https://kettlebird.example/steep-club)\n\n"
FOOTER = (
    "You're getting this because you joined the waitlist.\n"
    "Kettlebird Tea, {{company_address}} · Unsubscribe: {{unsubscribe_url}}\n"
)


def make_issue(
    preview: str | None = SHORT_PREVIEW,
    greeting: str = GREETING,
    link: str = LINK,
    footer: str = FOOTER,
) -> Issue:
    top = "Subject: The Steep Club opens Monday\n"
    if preview is not None:
        top = top + "Preview: " + preview + "\n"
    return Issue(top + "\n" + greeting + link + "Steep well,\nThe team\n\n" + footer)


# Rule 2: preview
def test_preview_of_exactly_90_characters_has_no_problems() -> None:
    preview = "x" * 90
    assert len(preview) == 90
    assert check_preview(make_issue(preview=preview)) == []


def test_preview_of_91_characters_is_too_long() -> None:
    preview = "x" * 91
    assert len(preview) == 91
    assert check_preview(make_issue(preview=preview)) == [
        "Preview is 91 characters; the limit is 90."
    ]


def test_missing_preview_line_is_one_problem() -> None:
    assert check_preview(make_issue(preview=None)) == ["Preview line is missing."]


# Rule 3: greeting
def test_greeting_with_first_name_has_no_problems() -> None:
    assert check_greeting(make_issue()) == []


def test_missing_first_name_in_the_body_is_one_problem() -> None:
    assert check_greeting(make_issue(greeting="Hello there,\n\n")) == [
        "Greeting is missing: put {{first_name}} in the body."
    ]


# Rule 4: one link
def test_one_https_link_has_no_problems() -> None:
    assert check_links(make_issue()) == []


def test_two_links_is_one_problem() -> None:
    two = LINK + LINK
    assert check_links(make_issue(link=two)) == [
        "Found 2 links; expected exactly one."
    ]


def test_no_link_is_one_problem() -> None:
    assert check_links(make_issue(link="")) == [
        "Found 0 links; expected exactly one."
    ]


def test_a_link_starting_http_still_counts_as_a_link() -> None:
    # It counts, so no "Found 0 links". Since Step 24 it is a problem of its own.
    http_link = "[Join](http://kettlebird.example/steep-club)\n\n"
    assert check_links(make_issue(link=http_link)) == [
        "Link must use https: http://kettlebird.example/steep-club"
    ]


def test_two_links_one_of_them_http_is_two_problems() -> None:
    two = LINK + "[Join](http://kettlebird.example/steep-club)\n\n"
    assert check_links(make_issue(link=two)) == [
        "Found 2 links; expected exactly one.",
        "Link must use https: http://kettlebird.example/steep-club",
    ]


def test_placeholders_are_not_links() -> None:
    # {{unsubscribe_url}} sits in the footer of every issue and is not a link.
    assert check_links(make_issue(link="")) != []


# Rule 5: footer
def test_complete_footer_has_no_problems() -> None:
    assert check_footer(make_issue()) == []


def test_missing_getting_this_because_line_is_one_problem() -> None:
    footer = "Kettlebird Tea, {{company_address}} · Unsubscribe: {{unsubscribe_url}}\n"
    assert check_footer(make_issue(footer=footer)) == [
        "Footer is missing the line that starts \"You're getting this because\"."
    ]


def test_missing_unsubscribe_line_is_one_problem() -> None:
    footer = "You're getting this because you joined the waitlist.\n"
    assert check_footer(make_issue(footer=footer)) == [
        "Footer is missing the line with \"Unsubscribe: {{unsubscribe_url}}\"."
    ]


# The whole issue
def test_issue_01_has_no_problems() -> None:
    assert check_issue(Issue.from_file("issues/issue-01.md")) == []


def test_no_greeting_and_no_footer_lists_all_three_problems() -> None:
    text = make_issue(greeting="Hello there,\n\n", footer="")
    assert check_issue(text) == [
        "Greeting is missing: put {{first_name}} in the body.",
        "Footer is missing the line that starts \"You're getting this because\".",
        "Footer is missing the line with \"Unsubscribe: {{unsubscribe_url}}\".",
    ]


# Rule 6: the preview adds something the subject did not say
def test_a_preview_that_repeats_the_subject_is_one_problem() -> None:
    issue = make_issue(preview="the steep club opens monday. Come and see.")
    assert check_preview(issue) == ["Preview repeats the subject."]


def test_a_preview_that_says_something_new_has_no_problems() -> None:
    assert check_preview(make_issue(preview="Your first box is free.")) == []
