"""Reading and counting subscribers."""

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class Subscriber:
    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: date
    consent: str

    @property
    def full_name(self) -> str:
        return self.first_name + " " + self.last_name


def read_subscribers(path: str) -> list[Subscriber]:
    with open(path, encoding="utf-8-sig") as file:
        lines = file.read().splitlines()
    subscribers: list[Subscriber] = []
    for line in lines[1:]:
        if line.strip() == "":
            continue
        first_name, last_name, email, group, joined_on, consent = line.split(",")
        subscribers.append(
            Subscriber(first_name, last_name, email, group, date.fromisoformat(joined_on), consent)
        )
    return subscribers


def count_by_group(subscribers: list[Subscriber]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for subscriber in subscribers:
        counts[subscriber.group] = counts.get(subscriber.group, 0) + 1
    return counts


def count_joined_since(subscribers: list[Subscriber], run_date: date, days: int) -> int:
    start = run_date - timedelta(days=days)
    return sum(1 for subscriber in subscribers if start <= subscriber.joined_on <= run_date)
