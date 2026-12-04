"""The rules in docs/email-rules.md."""

from mailroom.issue import Issue

SUBJECT_MAX = 50
PREVIEW_MAX = 90


def check_subject(issue: Issue) -> list[str]:
    if issue.subject is None:
        return ["Subject line is missing."]
    if issue.subject == "":
        return ["Subject is empty."]
    if len(issue.subject) > SUBJECT_MAX:
        return [f"Subject is {len(issue.subject)} characters; the limit is {SUBJECT_MAX}."]
    return []


def check_preview(issue: Issue) -> list[str]:
    if issue.preview is None:
        return ["Preview line is missing."]
    if len(issue.preview) > PREVIEW_MAX:
        return [f"Preview is {len(issue.preview)} characters; the limit is {PREVIEW_MAX}."]
    if issue.subject and issue.subject.casefold() in issue.preview.casefold():
        return ["Preview repeats the subject."]
    return []


def check_greeting(issue: Issue) -> list[str]:
    if "{{first_name}}" in issue.body:
        return []
    return ["Greeting is missing: put {{first_name}} in the body."]


def check_links(issue: Issue) -> list[str]:
    problems: list[str] = []
    if len(issue.links) != 1:
        problems.append(f"Found {len(issue.links)} links; expected exactly one.")
    problems.extend(f"Link must use https: {link}" for link in issue.links if link.startswith("http://"))
    return problems


def check_footer(issue: Issue) -> list[str]:
    lines = issue.body.splitlines()
    problems: list[str] = []
    if not any(line.startswith("You're getting this because") for line in lines):
        problems.append('Footer is missing the line that starts "You\'re getting this because".')
    if not any("Unsubscribe: {{unsubscribe_url}}" in line for line in lines):
        problems.append('Footer is missing the line with "Unsubscribe: {{unsubscribe_url}}".')
    return problems


def check_issue(issue: Issue) -> list[str]:
    return (
        check_subject(issue)
        + check_preview(issue)
        + check_greeting(issue)
        + check_links(issue)
        + check_footer(issue)
    )
