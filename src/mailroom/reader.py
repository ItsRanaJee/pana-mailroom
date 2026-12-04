"""Reading a subscriber file: outside data goes through the model here."""

import csv
from dataclasses import dataclass
from datetime import date

from pydantic import ValidationError

from mailroom.rules import check_meaning
from mailroom.subscribers import Subscriber


@dataclass
class Problem:
    row: int
    field: str
    message: str


@dataclass
class RowResult:
    row: int
    name: str
    subscriber: Subscriber | None
    problems: list[Problem]


def check_row(number: int, raw: dict[str, str], run_date: date | None) -> RowResult:
    name = raw.get("first_name") or "(no name)"
    try:
        subscriber = Subscriber.model_validate(raw)
    except ValidationError as error:
        problems = [Problem(number, str(e["loc"][0]), e["msg"]) for e in error.errors()]
        return RowResult(number, name, None, problems)
    if run_date is not None:
        meaning = check_meaning(subscriber, run_date)
        if meaning:
            return RowResult(number, name, None, [Problem(number, f, m) for f, m in meaning])
    return RowResult(number, name, subscriber, [])


def read_results(path: str, run_date: date | None = None) -> list[RowResult]:
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return [check_row(reader.line_num, raw, run_date) for raw in reader]


def read_subscribers(path: str) -> list[Subscriber]:
    return [result.subscriber for result in read_results(path) if result.subscriber is not None]
