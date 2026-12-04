"""The commands. The only module that prints or reads today's date."""

import sys
from datetime import date

from mailroom.checks import check_issue
from mailroom.schedule import next_send
from mailroom.subscribers import count_by_group, count_joined_since, count_subscribers


# The command line is the only place that reads today's date.
def get_run_date(args: list[str]) -> date:
    if "--run-date" in args:
        return date.fromisoformat(args[args.index("--run-date") + 1])
    return date.today()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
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
