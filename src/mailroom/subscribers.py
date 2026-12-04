"""Reading and counting subscribers."""

from datetime import date, timedelta


def read_rows(path: str) -> list[list[str]]:
    file = open(path, encoding="utf-8")
    text = file.read()
    file.close()
    lines = text.splitlines()
    rows: list[list[str]] = []
    for line in lines[1:]:
        if line.strip() != "":
            rows.append(line.split(","))
    return rows


def count_subscribers(path: str) -> int:
    return len(read_rows(path))


def count_by_group(path: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in read_rows(path):
        group = row[3]
        if group in counts:
            counts[group] = counts[group] + 1
        else:
            counts[group] = 1
    return counts


def count_joined_since(path: str, run_date: date, days: int) -> int:
    start = run_date - timedelta(days=days)
    count = 0
    for row in read_rows(path):
        joined_on = date.fromisoformat(row[4])
        if start <= joined_on <= run_date:
            count = count + 1
    return count
