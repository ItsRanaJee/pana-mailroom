"""The guard a Claude Code hook calls before an email tool runs.

It reads the tool call as JSON. For the two send tools, every to, cc and bcc
address must pass our recipient rule. Anything it cannot read is refused.
"""

import re
from typing import Any

from pydantic import BaseModel, ValidationError

from mailroom.recipients import is_practice_address, refusal

SEND_ONE = "send-email"
SEND_BATCH = "send-batch-emails"
FIELDS = ("to", "cc", "bcc")
NAMED = re.compile(r"[^<>]*<([^<>]+)>")  # "Name <a@example.com>"


class ToolCall(BaseModel):
    tool_name: str
    tool_input: dict[str, Any] = {}


def check_message(message: object) -> list[str]:
    if not isinstance(message, dict):
        return ["Refused: an email in the call could not be read."]
    reasons: list[str] = []
    found = 0
    for field in FIELDS:
        value = message.get(field)
        if value is None:
            continue
        for address in value if isinstance(value, list) else [value]:
            found += 1
            text = str(address).strip()
            named = NAMED.fullmatch(text)
            if not is_practice_address(named.group(1) if named else text):
                reasons.append(refusal(text))
    if found == 0:
        reasons.append("Refused: an email with no recipient could not be checked.")
    return reasons


def check_call(raw: str) -> list[str]:
    """Why this tool call must be stopped. An empty list lets it through."""
    try:
        call = ToolCall.model_validate_json(raw)
    except ValidationError:
        return ["Refused: the tool call could not be read, so it was stopped to be safe."]
    tool = call.tool_name.split("__")[-1]  # mcp__resend__send-email
    if tool == SEND_ONE:
        return check_message(call.tool_input)
    if tool == SEND_BATCH:
        emails = call.tool_input.get("emails")
        if not isinstance(emails, list) or not emails:
            return ["Refused: no emails found in the batch, so it was stopped to be safe."]
        return [reason for email in emails for reason in check_message(email)]
    return []
