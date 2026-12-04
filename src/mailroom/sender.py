"""Talking to the practice mail server over its REST API."""

import os
from collections.abc import Mapping

import httpx

from mailroom.errors import InputError, SendError
from mailroom.recipients import is_practice_address, refusal

DEFAULT_URL = "http://localhost:4000"
DEFAULT_KEY = "re_practice"  # a made-up key that only the practice server sees
SENDER = "onboarding@resend.dev"
START_SERVER = "npx emulate@0.12.3 start --service resend"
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


def make_async_client(url: str, key: str, transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    require_local(url)
    return httpx.AsyncClient(
        base_url=url,
        headers={"Authorization": f"Bearer {key}"},
        transport=transport,
        trust_env=False,
        timeout=10,
    )


def email_body(to: str, subject: str, text: str) -> dict[str, str]:
    require_practice_address(to)
    return {"from": SENDER, "to": to, "subject": subject, "text": text}


async def send_email_async(client: httpx.AsyncClient, to: str, subject: str, text: str, key: str) -> str:
    body = email_body(to, subject, text)
    try:
        response = await client.post("/emails", json=body, headers={"Idempotency-Key": key})
    except httpx.TransportError as error:
        raise no_answer(error, client.base_url) from None
    return check_response(response).json()["id"]


def make_client(url: str, key: str, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    require_local(url)
    return httpx.Client(
        base_url=url,
        headers={"Authorization": f"Bearer {key}"},
        transport=transport,
        trust_env=False,
        timeout=10,
    )


def server_message(response: httpx.Response) -> str:
    try:
        return str(response.json()["message"])
    except (ValueError, KeyError, TypeError):
        return response.reason_phrase


def check_response(response: httpx.Response) -> httpx.Response:
    """Each status on purpose, in plain words. Nothing here retries."""
    status = response.status_code
    if response.is_success:
        return response
    message = server_message(response)
    if status == 401:
        raise SendError("The server rejected the key (401): check RESEND_API_KEY.", status)
    if status == 404:
        raise SendError(f"The server does not know that id (404): {message}", status)
    if status == 422:
        raise SendError(f"The server refused the email (422): {message}", status)
    raise SendError(f"The server answered {status}: {message}", status)


def no_answer(error: httpx.TransportError, url: httpx.URL) -> SendError:
    if isinstance(error, httpx.ConnectError):
        return SendError(f"The practice server is not running at {url}. Start it with: {START_SERVER}")
    if isinstance(error, httpx.TimeoutException):
        return SendError(f"The server at {url} did not answer in time.")
    return SendError(f"The connection to {url} failed: {error}")


def request(
    client: httpx.Client,
    method: str,
    path: str,
    body: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    try:
        response = client.request(method, path, json=body, headers=headers)
    except httpx.TransportError as error:
        raise no_answer(error, client.base_url) from None
    return check_response(response)


def send_email(client: httpx.Client, to: str, subject: str, text: str, key: str | None = None) -> tuple[int, str]:
    headers = {"Idempotency-Key": key} if key else None
    response = request(client, "POST", "/emails", email_body(to, subject, text), headers)
    return response.status_code, response.json()["id"]


def get_email(client: httpx.Client, email_id: str) -> dict[str, str]:
    response = request(client, "GET", f"/emails/{email_id}")
    return response.json()
