# The `resend` SDK (2.56.3) next to our httpx code

Paths are inside the installed package, `resend/`.

| Question | Where | Answer |
| --- | --- | --- |
| Where is the request built? | `request.py:41` (URL), `request.py:92` `make_request` | `api_url` + path, JSON body, Bearer header |
| Where does an error become an exception? | `request.py:52`, `exceptions.py:229` `raise_for_code_and_type` | Any 4xx or 5xx becomes a `ResendError` subclass; a failed connection becomes code 500, `HttpClientError` |
| Timeout? | `http_client_requests.py:13` | 30 seconds |
| Does it retry? | `request.py`, `http_client_requests.py` | No. There is no retry code. |
| Idempotency? | `request.py:85` | Sends `Idempotency-Key` only if we pass one |

## Side by side

httpx (`src/mailroom/sender.py`) and the SDK (`src/mailroom/sdk_send.py`) send the same email.

## Decision: Mailroom keeps httpx

- We see every status and decide what each one means. The SDK reports "no
  connection" as a 500, so we could not tell it apart from a server error.
- The async send and the localhost guard are already ours.
- Neither version retries, so the retry is our code either way (`retry.py`).
