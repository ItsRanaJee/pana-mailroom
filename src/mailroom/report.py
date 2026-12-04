"""What happened to the last send: outbox/sent.json and its summary."""

from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from mailroom.bulk import SendResult
from mailroom.errors import InputError

RESULTS = TypeAdapter(list[SendResult])


def write_results(results: list[SendResult], folder: str) -> Path:
    path = Path(folder) / "sent.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(RESULTS.dump_json(results, indent=2) + b"\n")
    return path


def read_results_file(folder: str) -> list[SendResult]:
    path = Path(folder) / "sent.json"
    try:
        return RESULTS.validate_json(path.read_bytes())
    except FileNotFoundError:
        raise InputError(f"There is no {path}. Send an issue first.") from None
    except ValidationError:
        raise InputError(f"{path} is not a valid list of send results.") from None


def sent_by_group(results: list[SendResult]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for result in results:
        counts.setdefault(result.group, 0)
        if result.status == "sent":
            counts[result.group] += 1
    return counts


def failures(results: list[SendResult]) -> list[str]:
    return [f"failed: {r.to}: {r.error}" for r in results if r.status == "failed"]
