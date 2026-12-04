"""No server needed: httpx.MockTransport stands in for it."""

import json

import httpx
import pytest

from mailroom.errors import InputError, SendError
from mailroom.sender import get_email, make_client, send_email, settings

URL = "http://localhost:4000"


def test_address_and_key_default_to_the_practice_server() -> None:
    assert settings({}) == (URL, "re_practice")


def test_address_and_key_come_from_the_environment() -> None:
    env = {"RESEND_API_URL": "http://127.0.0.1:5000", "RESEND_API_KEY": "re_other"}
    assert settings(env) == ("http://127.0.0.1:5000", "re_other")


def test_sends_a_post_with_a_bearer_key_and_a_json_body() -> None:
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"id": "abc"})

    with make_client(URL, "re_practice", httpx.MockTransport(answer)) as client:
        assert send_email(client, "delivered@resend.dev", "Hi", "Body") == (200, "abc")
    request = seen[0]
    assert (request.method, str(request.url)) == ("POST", URL + "/emails")
    assert request.headers["Authorization"] == "Bearer re_practice"
    assert json.loads(request.content) == {
        "from": "onboarding@resend.dev", "to": "delivered@resend.dev", "subject": "Hi", "text": "Body"
    }


@pytest.mark.parametrize("url", ["https://api.resend.com", "http://localhost.evil.example", "http://localhost@evil.example"])
def test_refuses_any_server_that_is_not_localhost(url: str) -> None:
    with pytest.raises(InputError):
        make_client(url, "re_practice")


@pytest.mark.parametrize("address", ["sara.ali@example.net", "a@gmail.invalid,b@example.com", "x@example.com.evil.example"])
def test_refuses_other_recipients_before_any_request(address: str) -> None:
    def never(request: httpx.Request) -> httpx.Response:
        raise AssertionError("a request was made")

    with make_client(URL, "k", httpx.MockTransport(never)) as client, pytest.raises(InputError):
        send_email(client, address, "Hi", "Body")


def failing(status: int, message: str) -> tuple[httpx.MockTransport, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json={"statusCode": status, "name": "error", "message": message})

    return httpx.MockTransport(answer), seen


def test_422_shows_the_servers_message_and_is_not_retried() -> None:
    transport, seen = failing(422, "Missing required field: subject")
    with make_client(URL, "k", transport) as client, pytest.raises(SendError, match="Missing required field: subject"):
        send_email(client, "delivered@resend.dev", "", "Body")
    assert len(seen) == 1


def test_404_says_the_id_is_unknown() -> None:
    transport, _ = failing(404, "Email not found")
    with make_client(URL, "k", transport) as client, pytest.raises(SendError, match="does not know that id"):
        get_email(client, "does-not-exist")


def test_401_says_to_check_the_key_and_is_not_retried() -> None:
    transport, seen = failing(401, "API key is invalid")
    with make_client(URL, "wrong", transport) as client, pytest.raises(SendError, match="check RESEND_API_KEY"):
        send_email(client, "delivered@resend.dev", "Hi", "Body")
    assert len(seen) == 1


def test_no_connection_says_how_to_start_the_server() -> None:
    def refused(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with make_client(URL, "k", httpx.MockTransport(refused)) as client, pytest.raises(SendError, match="npx emulate"):
        send_email(client, "delivered@resend.dev", "Hi", "Body")
