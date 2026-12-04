"""Our own rules: what a well-shaped subscriber must also mean.

The model cannot know the run date: it sees one row, and the date comes from
outside. So both meaning rules live here, where the run date is passed in.
"""

from datetime import date

from mailroom.subscribers import Subscriber

OUR_DOMAIN = "@example.com"


def check_meaning(subscriber: Subscriber, run_date: date) -> list[tuple[str, str]]:
    problems: list[tuple[str, str]] = []
    if not subscriber.email.lower().endswith(OUR_DOMAIN):
        problems.append(("email", f"address is not at {OUR_DOMAIN}"))
    if subscriber.joined_on > run_date:
        problems.append(("joined_on", f"joined after the run date {run_date}"))
    return problems
