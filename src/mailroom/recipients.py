"""Who may receive practice mail. The one copy of this rule."""

import re

PRACTICE_ADDRESS = re.compile(r"[^@\s,;<>\"]+@(example\.com|resend\.dev)", re.IGNORECASE)


def is_practice_address(address: str) -> bool:
    return PRACTICE_ADDRESS.fullmatch(address.strip()) is not None


def refusal(address: str) -> str:
    return f"Refused {address}: practice mail goes only to @example.com and @resend.dev."
