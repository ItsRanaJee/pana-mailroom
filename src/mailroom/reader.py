"""Reading a subscriber file: outside data goes through the model here."""

import csv
from dataclasses import dataclass

from pydantic import ValidationError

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


def check_row(number: int, raw: dict[str, str]) -> RowResult:
    name = raw.get("first_name") or "(no name)"
    try:
        return RowResult(number, name, Subscriber.model_validate(raw), [])
    except ValidationError as error:
        problems = [Problem(number, str(e["loc"][0]), e["msg"]) for e in error.errors()]
        return RowResult(number, name, None, problems)


def read_results(path: str) -> list[RowResult]:
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return [check_row(reader.line_num, raw) for raw in reader]


def read_subscribers(path: str) -> list[Subscriber]:
    return [result.subscriber for result in read_results(path) if result.subscriber is not None]
