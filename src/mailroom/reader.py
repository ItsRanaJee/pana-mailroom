"""Reading a subscriber file: outside data goes through the model here.

Two kinds of trouble. A file we cannot use at all (missing, wrong columns) stops
everything with InputError. A bad row is reported, and the good rows carry on.
"""

import csv
from dataclasses import dataclass
from datetime import date

from pydantic import ValidationError

from mailroom.errors import InputError
from mailroom.rules import check_meaning
from mailroom.subscribers import Subscriber

COLUMNS = ["first_name", "last_name", "email", "group", "joined_on", "consent"]


@dataclass
class Problem:
    row: int
    field: str
    message: str

    def __str__(self) -> str:
        return f"row {self.row}, {self.field}: {self.message}"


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
    try:
        with open(path, encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames != COLUMNS:
                raise InputError(f"{path} has the wrong columns; expected {','.join(COLUMNS)}.")
            return [check_row(reader.line_num, raw, run_date) for raw in reader]
    except FileNotFoundError:
        raise InputError(f"There is no file at {path}.") from None
    except UnicodeDecodeError:
        raise InputError(f"{path} is not a UTF-8 text file.") from None


def load_subscribers(
    path: str, run_date: date | None = None, strict: bool = False
) -> tuple[list[Subscriber], list[Problem]]:
    good: list[Subscriber] = []
    problems: list[Problem] = []
    for result in read_results(path, run_date):
        if result.subscriber is not None:
            good.append(result.subscriber)
        problems.extend(result.problems)
        if strict and problems:
            return good, problems[:1]
    return good, problems
