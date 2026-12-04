"""Talking to the practice mail server over its REST API."""

import os
from collections.abc import Mapping

import httpx

from mailroom.errors import InputError
from mailroom.recipients import is_practice_address, refusal

DEFAULT_URL = "http://localhost:4000"
DEFAULT_KEY = "re_practice"  # a made-up key that only the practice server sees
SENDER = "onboarding@resend.dev"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def settings(env: Mapping[str, str] = os.environ) -> tuple[str, str]:
    """The server's address and the key, from the environment."""
    return env.get("RESEND_API_URL", DEFAULT_URL), env.get("RESEND_API_KEY", DEFAULT_KEY)


def require_local(url: str) -> None:
    if httpx.URL(url).host not in LOCAL_HOSTS:
        raise InputError(f"Refused to send to {url}: sending works only against localhost.")


def require_practice_address(address: str) -> None:
    if not is_practice_address(address):
        raise InputError(refusal(address))


def make_client(url: str, key: str, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    require_local(url)
    return httpx.Client(
        base_url=url,
        headers={"Authorization": f"Bearer {key}"},
        transport=transport,
        trust_env=False,
        timeout=10,
    )


def send_email(client: httpx.Client, to: str, subject: str, text: str) -> tuple[int, str]:
    require_practice_address(to)
    response = client.post("/emails", json={"from": SENDER, "to": to, "subject": subject, "text": text})
    response.raise_for_status()
    return response.status_code, response.json()["id"]


def get_email(client: httpx.Client, email_id: str) -> dict[str, str]:
    response = client.get(f"/emails/{email_id}")
    response.raise_for_status()
    return response.json()
