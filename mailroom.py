import sys
from datetime import date, timedelta


def read_rows(path):
    file = open(path, encoding="utf-8")
    text = file.read()
    file.close()
    lines = text.splitlines()
    rows = []
    for line in lines[1:]:
        if line.strip() != "":
            rows.append(line.split(","))
    return rows


def count_subscribers(path):
    return len(read_rows(path))


def count_by_group(path):
    counts = {}
    for row in read_rows(path):
        group = row[3]
        if group in counts:
            counts[group] = counts[group] + 1
        else:
            counts[group] = 1
    return counts


def count_joined_since(path, run_date, days):
    start = run_date - timedelta(days=days)
    count = 0
    for row in read_rows(path):
        joined_on = date.fromisoformat(row[4])
        if start <= joined_on <= run_date:
            count = count + 1
    return count


def next_send(run_date):
    if run_date.month == 12:
        first = date(run_date.year + 1, 1, 1)
    else:
        first = date(run_date.year, run_date.month + 1, 1)
    days_to_monday = (7 - first.weekday()) % 7
    return first + timedelta(days=days_to_monday)


SUBJECT_MAX = 50


def check_subject(issue_text):
    problems = []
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


def check_preview(issue_text):
    problems = []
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


def check_greeting(issue_text):
    if "{{first_name}}" in issue_text:
        return []
    return ["Greeting is missing: put {{first_name}} in the body."]


def check_links(issue_text):
    count = issue_text.count("](https://") + issue_text.count("](http://")
    if count == 1:
        return []
    return ["Found " + str(count) + " links; expected exactly one."]


def check_footer(issue_text):
    problems = []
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


def check_issue(issue_text):
    problems = []
    problems = problems + check_subject(issue_text)
    problems = problems + check_preview(issue_text)
    problems = problems + check_greeting(issue_text)
    problems = problems + check_links(issue_text)
    problems = problems + check_footer(issue_text)
    return problems


# The command line is the only place that reads today's date.
def get_run_date(args):
    if "--run-date" in args:
        return date.fromisoformat(args[args.index("--run-date") + 1])
    return date.today()


if len(sys.argv) > 1 and sys.argv[1] == "subscribers":
    path = "data/subscribers.csv"
    if "--since-days" in sys.argv:
        days = int(sys.argv[sys.argv.index("--since-days") + 1])
        run_date = get_run_date(sys.argv)
        print("Joined in the last", days, "days:", count_joined_since(path, run_date, days))
    else:
        print("Total:", count_subscribers(path))
        groups = count_by_group(path)
        for group in groups:
            print(group + ":", groups[group])

if len(sys.argv) > 1 and sys.argv[1] == "next-send":
    print("Next send:", next_send(get_run_date(sys.argv)))

if len(sys.argv) > 1 and sys.argv[1] == "check":
    issue_text = open(sys.argv[2], encoding="utf-8").read()
    found = check_issue(issue_text)
    if len(found) == 0:
        print("OK")
    else:
        for problem in found:
            print(problem)
        sys.exit(1)
