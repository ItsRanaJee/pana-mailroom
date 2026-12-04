"""The rules in docs/email-rules.md."""

SUBJECT_MAX = 50


def check_subject(issue_text: str) -> list[str]:
    problems: list[str] = []
    subject = None
    for line in issue_text.splitlines():
        if line.startswith("Subject:"):
            subject = line[len("Subject:"):].strip()
            break
    if subject is None:
        problems.append("Subject line is missing.")
    elif subject == "":
        problems.append("Subject is empty.")
    elif len(subject) > SUBJECT_MAX:
        problems.append(
            "Subject is " + str(len(subject)) + " characters; the limit is " + str(SUBJECT_MAX) + "."
        )
    return problems


PREVIEW_MAX = 90


def check_preview(issue_text: str) -> list[str]:
    problems: list[str] = []
    preview = None
    for line in issue_text.splitlines():
        if line.startswith("Preview:"):
            preview = line[len("Preview:"):].strip()
            break
    if preview is None:
        problems.append("Preview line is missing.")
    elif len(preview) > PREVIEW_MAX:
        problems.append(
            "Preview is " + str(len(preview)) + " characters; the limit is " + str(PREVIEW_MAX) + "."
        )
    return problems


def check_greeting(issue_text: str) -> list[str]:
    if "{{first_name}}" in issue_text:
        return []
    return ["Greeting is missing: put {{first_name}} in the body."]


def check_links(issue_text: str) -> list[str]:
    count = issue_text.count("](https://") + issue_text.count("](http://")
    if count == 1:
        return []
    return ["Found " + str(count) + " links; expected exactly one."]


def check_footer(issue_text: str) -> list[str]:
    problems: list[str] = []
    has_because = False
    has_unsubscribe = False
    for line in issue_text.splitlines():
        if line.startswith("You're getting this because"):
            has_because = True
        if "Unsubscribe: {{unsubscribe_url}}" in line:
            has_unsubscribe = True
    if not has_because:
        problems.append("Footer is missing the line that starts \"You're getting this because\".")
    if not has_unsubscribe:
        problems.append("Footer is missing the line with \"Unsubscribe: {{unsubscribe_url}}\".")
    return problems


def check_issue(issue_text: str) -> list[str]:
    problems: list[str] = []
    problems = problems + check_subject(issue_text)
    problems = problems + check_preview(issue_text)
    problems = problems + check_greeting(issue_text)
    problems = problems + check_links(issue_text)
    problems = problems + check_footer(issue_text)
    return problems
