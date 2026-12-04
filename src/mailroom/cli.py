"""The commands. The only module that prints or reads today's date.

Exit codes: 0 all good, 1 problems were found, 2 the input could not be used.
"""

import argparse
import asyncio
import io
import sys
import time
from datetime import date
from pathlib import Path

from mailroom.bulk import SendResult, send_all
from mailroom.checks import check_issue
from mailroom.errors import InputError, SendError
from mailroom.guard import check_call
from mailroom.issue import Issue
from mailroom.plan import Plan, PlannedEmail, build_plan, check_plan, fill, read_plan, write_plan
from mailroom.reader import load_subscribers, read_results
from mailroom.report import failures, read_results_file, sent_by_group, write_results
from mailroom.retry import idempotency_key, with_retry
from mailroom.schedule import next_send
from mailroom.sender import get_email, make_async_client, make_client, require_practice_address, send_email, send_email_async, settings
from mailroom.subscribers import count_by_group, count_joined_since

SUBSCRIBERS = "data/subscribers.csv"


def positive(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def build_parser() -> argparse.ArgumentParser:
    run_date = argparse.ArgumentParser(add_help=False)
    run_date.add_argument("--run-date", type=date.fromisoformat, help="YYYY-MM-DD; default is today")

    people = argparse.ArgumentParser(add_help=False)
    people.add_argument("--subscribers", default=SUBSCRIBERS, help="the subscriber file to read")

    parser = argparse.ArgumentParser(prog="mailroom", description="Check and send the Steep Club newsletter.")
    commands = parser.add_subparsers(dest="command", required=True)

    subscribers = commands.add_parser("subscribers", parents=[run_date, people], help="count subscribers")
    subscribers.add_argument("--since-days", type=int, help="count who joined in the last N days")
    subscribers.add_argument("--strict", action="store_true", help="stop at the first bad row")

    imports = commands.add_parser("import", parents=[run_date], help="check a file of new sign-ups")
    imports.add_argument("file")

    commands.add_parser("next-send", parents=[run_date], help="the next send date")

    commands.add_parser("guard", help="for a Claude Code hook: read a tool call on stdin")

    check = commands.add_parser("check", help="check an issue against the rules")
    check.add_argument("issue")

    send = commands.add_parser("send", parents=[run_date, people], help="send an issue to every subscriber")
    send.add_argument("issue", nargs="?")
    send.add_argument("--dry-run", action="store_true", help="write outbox/plan.json and send nothing")
    send.add_argument("--from-plan", action="store_true", help="read the plan back and check it again")
    send.add_argument("--outbox", default="outbox")
    send.add_argument("--latency", type=float, default=0, help="seconds to wait before each request")
    send.add_argument("--at-once", type=positive, default=1, help="how many requests may run at once")

    summary = commands.add_parser("report", help="summarise the last send")
    summary.add_argument("--outbox", default="outbox")

    one = commands.add_parser("send-one", help="send an issue to one practice address")
    one.add_argument("issue")
    one.add_argument("--to", required=True)

    get = commands.add_parser("get", help="look up one sent email by its id")
    get.add_argument("id")
    return parser


def report(lines: list[str]) -> int:
    for line in lines:
        print(line)
    return 1 if lines else 0


def make_plan(args: argparse.Namespace, run_date: date) -> tuple[Plan | None, list[str]]:
    """The plan to send, or the problems that stop it."""
    if args.from_plan:
        plan = read_plan(args.outbox)
    else:
        if args.issue is None:
            raise InputError("Name an issue file, or use --from-plan.")
        issue = Issue.from_file(args.issue)
        found = check_issue(issue)
        if found:
            return None, found
        subscribers, bad_rows = load_subscribers(args.subscribers, run_date)
        if bad_rows:
            return None, [str(p) for p in bad_rows]
        plan = build_plan(issue, Path(args.issue).stem, subscribers, run_date)
    found = check_plan(plan)
    return (None, found) if found else (plan, [])


async def deliver(plan: Plan, at_once: int, latency: float) -> list[SendResult]:
    url, key = settings()
    async with make_async_client(url, key) as client:

        async def send_one(email: PlannedEmail) -> str:
            key = idempotency_key(plan.issue, email.to)

            def log(number: int, wait: float, error: SendError) -> None:
                print(f"retry {email.to}: try {number} after {wait:.0f}s ({error})", file=sys.stderr)

            return await with_retry(lambda: send_email_async(client, email.to, email.subject, email.text, key), log)

        return await send_all(plan.emails, send_one, at_once, latency)


def run_send(args: argparse.Namespace, run_date: date) -> int:
    plan, problems = make_plan(args, run_date)
    if plan is None:
        return report(problems)
    if args.dry_run:
        if args.from_plan:
            print(f"OK: the plan has {len(plan.emails)} emails and passes the checks.")
        else:
            path = write_plan(plan, args.outbox)
            print(f"Dry run: {len(plan.emails)} emails written to {path}. Nothing was sent.")
        return 0
    start = time.perf_counter()
    results = asyncio.run(deliver(plan, args.at_once, args.latency))
    seconds = time.perf_counter() - start
    path = write_results(results, args.outbox)
    failed = failures(results)
    print(f"Sent {len(results) - len(failed)} of {len(results)} emails in {seconds:.1f} seconds. Results in {path}.")
    return report(failed)


def run_send_one(args: argparse.Namespace) -> int:
    require_practice_address(args.to)
    issue = Issue.from_file(args.issue)
    found = check_issue(issue)
    if found:
        return report(found)
    url, key = settings()
    with make_client(url, key) as client:
        key = idempotency_key(Path(args.issue).stem, args.to)
        status, email_id = send_email(client, args.to, issue.subject or "", fill(issue, "there"), key)
        print(f"Sent: status {status}, id {email_id}")
        email = get_email(client, email_id)
        print(f"Server status: {email.get('last_event')}, created {email.get('created_at')}")
    return 0


def run_guard() -> int:
    """Exit 2 tells Claude Code to stop the tool call and read the reason."""
    if isinstance(sys.stdin, io.TextIOWrapper):
        sys.stdin.reconfigure(encoding="utf-8-sig", errors="replace")
    reasons = check_call(sys.stdin.read())
    for reason in reasons:
        print(reason, file=sys.stderr)
    return 2 if reasons else 0


def run(args: argparse.Namespace, run_date: date) -> int:
    if args.command == "guard":
        return run_guard()
    if args.command == "send-one":
        return run_send_one(args)
    if args.command == "get":
        url, key = settings()
        with make_client(url, key) as client:
            email = get_email(client, args.id)
        print(f"Server status: {email.get('last_event')}, created {email.get('created_at')}")
        return 0

    if args.command == "send":
        return run_send(args, run_date)
    if args.command == "report":
        results = read_results_file(args.outbox)
        for group, count in sent_by_group(results).items():
            print(f"{group}: {count} sent")
        failed = failures(results)
        if not failed:
            print("No failures.")
        return report(failed)

    if args.command == "subscribers":
        good, problems = load_subscribers(args.subscribers, run_date, args.strict)
        if args.strict and problems:
            return report([str(p) for p in problems])
        if args.since_days is not None:
            print("Joined in the last", args.since_days, "days:", count_joined_since(good, run_date, args.since_days))
        else:
            print("Total:", len(good))
            for group, count in count_by_group(good).items():
                print(f"{group}: {count}")
        return report([str(p) for p in problems])

    if args.command == "import":
        results = read_results(args.file, run_date)
        for result in results:
            if result.problems:
                reasons = "; ".join(f"{p.field}: {p.message}" for p in result.problems)
                print(f"row {result.row} {result.name}: rejected ({reasons})")
            else:
                print(f"row {result.row} {result.name}: accepted")
        return 1 if any(result.problems for result in results) else 0

    if args.command == "next-send":
        print("Next send:", next_send(run_date))
        return 0

    problems = check_issue(Issue.from_file(args.issue))
    if not problems:
        print("OK")
    return report(problems)


def main(argv: list[str] | None = None) -> None:
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    # The command line is the only place that reads today's date.
    run_date = getattr(args, "run_date", None) or date.today()
    try:
        code = run(args, run_date)
    except InputError as error:
        print(error, file=sys.stderr)
        code = 2
    except SendError as error:
        print(error, file=sys.stderr)
        code = 1
    sys.exit(code)
