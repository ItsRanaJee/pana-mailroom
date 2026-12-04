"""The same single send with the vendor's SDK, kept to compare (docs/sdk-notes.md)."""

import resend

from mailroom.sender import SENDER, require_local, require_practice_address


def send_with_sdk(url: str, key: str, to: str, subject: str, text: str, idempotency_key: str) -> str:
    require_local(url)
    require_practice_address(to)
    resend.api_url = url
    resend.api_key = key
    sent = resend.Emails.send(
        {"from": SENDER, "to": to, "subject": subject, "text": text},
        {"idempotency_key": idempotency_key},
    )
    return sent["id"]
