"""The send plan: what would go out, as JSON, checked again when read back."""

from datetime import date
from pathlib import Path

from pydantic import BaseModel, EmailStr, ValidationError

from mailroom.checks import SUBJECT_MAX
from mailroom.errors import InputError
from mailroom.issue import Issue
from mailroom.recipients import is_practice_address, refusal
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://kettlebird.example/unsubscribe"


class PlannedEmail(BaseModel):
    to: EmailStr
    group: str
    subject: str
    text: str


class Plan(BaseModel):
    issue: str
    run_date: date
    emails: list[PlannedEmail]


def fill(issue: Issue, first_name: str) -> str:
    text = issue.personalize(first_name)
    return text.replace("{{company_address}}", COMPANY_ADDRESS).replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)


def build_plan(issue: Issue, name: str, subscribers: list[Subscriber], run_date: date) -> Plan:
    emails = [
        PlannedEmail(to=s.email, group=s.group, subject=issue.subject or "", text=fill(issue, s.first_name))
        for s in subscribers
    ]
    return Plan(issue=name, run_date=run_date, emails=emails)


def check_plan(plan: Plan) -> list[str]:
    problems: list[str] = []
    for number, email in enumerate(plan.emails, start=1):
        where = f"email {number} to {email.to}"
        if not email.subject.strip():
            problems.append(f"{where}: Subject is empty.")
        if len(email.subject) > SUBJECT_MAX:
            problems.append(f"{where}: Subject is {len(email.subject)} characters; the limit is {SUBJECT_MAX}.")
        if "{{" in email.subject or "{{" in email.text:
            problems.append(f"{where}: a {{{{...}}}} placeholder is not filled.")
        if not is_practice_address(email.to):
            problems.append(refusal(email.to))
    return problems


def write_plan(plan: Plan, folder: str) -> Path:
    path = Path(folder) / "plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(plan.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return path


def read_plan(folder: str) -> Plan:
    path = Path(folder) / "plan.json"
    try:
        return Plan.model_validate_json(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise InputError(f"There is no plan at {path}. Run send --dry-run first.") from None
    except (ValidationError, UnicodeDecodeError):
        raise InputError(f"{path} is not a valid plan.") from None
