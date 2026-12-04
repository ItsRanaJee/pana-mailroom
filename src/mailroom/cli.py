"""The commands. The only module that prints or reads today's date."""

import io
import sys
from datetime import date

from mailroom.checks import check_issue
from mailroom.issue import Issue
from mailroom.reader import read_results, read_subscribers
from mailroom.schedule import next_send
from mailroom.subscribers import count_by_group, count_joined_since


# The command line is the only place that reads today's date.
def get_run_date(args: list[str]) -> date:
    if "--run-date" in args:
        return date.fromisoformat(args[args.index("--run-date") + 1])
    return date.today()


def main() -> None:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    command = args[0] if args else ""

    if command == "subscribers":
        subscribers = read_subscribers("data/subscribers.csv")
        if "--since-days" in args:
            days = int(args[args.index("--since-days") + 1])
            print("Joined in the last", days, "days:", count_joined_since(subscribers, get_run_date(args), days))
        else:
            print("Total:", len(subscribers))
            for group, count in count_by_group(subscribers).items():
                print(f"{group}: {count}")

    if command == "import":
        for result in read_results(args[1], get_run_date(args)):
            if result.problems:
                reasons = "; ".join(f"{p.field}: {p.message}" for p in result.problems)
                print(f"row {result.row} {result.name}: rejected ({reasons})")
            else:
                print(f"row {result.row} {result.name}: accepted")

    if command == "next-send":
        print("Next send:", next_send(get_run_date(args)))

    if command == "check":
        problems = check_issue(Issue.from_file(args[1]))
        if not problems:
            print("OK")
        else:
            for problem in problems:
                print(problem)
            sys.exit(1)
