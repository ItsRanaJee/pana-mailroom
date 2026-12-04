"""One newsletter issue: what it knows and what it can do."""

import re

from mailroom.errors import InputError

LINK = re.compile(r"\]\((https?://[^)\s]+)\)")


class Issue:
    def __init__(self, text: str) -> None:
        self.subject: str | None = None
        self.preview: str | None = None
        body: list[str] = []
        for line in text.splitlines():
            if self.subject is None and line.startswith("Subject:"):
                self.subject = line.removeprefix("Subject:").strip()
            elif self.preview is None and line.startswith("Preview:"):
                self.preview = line.removeprefix("Preview:").strip()
            else:
                body.append(line)
        self.body = "\n".join(body).strip()

    @classmethod
    def from_file(cls, path: str) -> "Issue":
        try:
            with open(path, encoding="utf-8-sig") as file:
                return cls(file.read())
        except FileNotFoundError:
            raise InputError(f"There is no file at {path}.") from None
        except UnicodeDecodeError:
            raise InputError(f"{path} is not a UTF-8 text file.") from None

    @property
    def links(self) -> list[str]:
        return LINK.findall(self.body)

    def personalize(self, first_name: str) -> str:
        return self.body.replace("{{first_name}}", first_name)
