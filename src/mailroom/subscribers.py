"""The Subscriber model, and counting subscribers."""

from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Subscriber(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    first_name: str = Field(min_length=1)
    last_name: str
    email: EmailStr
    group: Literal["learners", "builders", "leaders"]
    joined_on: date
    consent: str = Field(min_length=1)

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


def count_by_group(subscribers: list[Subscriber]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for subscriber in subscribers:
        counts[subscriber.group] = counts.get(subscriber.group, 0) + 1
    return counts


def count_joined_since(subscribers: list[Subscriber], run_date: date, days: int) -> int:
    start = run_date - timedelta(days=days)
    return sum(1 for subscriber in subscribers if start <= subscriber.joined_on <= run_date)
