# reatch

The official Python library for the [re@ch](https://reatch.eu) email API.

```python
import reatch

client = reatch.Client()  # reads REATCH_API_KEY
client.emails.send(
    {"from": "Lena <lena@acme.eu>", "to": "jonas@example.de", "subject": "Hi", "html": "<p>Hi</p>"}
)
```

- A synchronous `Client`, an `AsyncClient` for asyncio, and a module-level style (`reatch.Emails.send(...)`), with the same methods.
- Retries with backoff, an idempotency key on every POST, per-attempt timeouts, typed errors, auto-pagination and webhook verification are built in.
- Fully typed (`py.typed`): every request, response and webhook event is a `TypedDict`, checked by mypy and pyright.
- One dependency, [httpx](https://www.python-httpx.org/). Python 3.11 or later.
- A Django email backend, in the `reatch[django]` extra.
- No telemetry: the library sends nothing anywhere except the API you configure.

Documentation: [Quickstart for Python](https://docs.reatch.eu/quickstart/python). Moving from another provider? See the [migration guide](https://docs.reatch.eu/migrate/resend).

## Install

```sh
pip install reatch
pip install "reatch[django]"   # with the Django email backend (Django 5.2 or 6.0)
```

## Configuration

```python
import reatch

# The key: the argument, else REATCH_API_KEY.
client = reatch.Client()

# Every option, with its default.
custom = reatch.Client(
    "rch_test_…",
    base_url="https://api.reatch.eu",  # else REATCH_BASE_URL, else https://api.reatch.eu
    timeout=30.0,  # seconds per attempt
    max_retries=2,  # retries after the first attempt (3 attempts in total); 0 disables them
    http_client=None,  # your own httpx.Client (a proxy, a certificate authority, tests)
)

print(client.mode, custom.mode)  # "live" for rch_live_ keys, "test" for rch_test_ keys
```

| Setting | Argument | Module level | Environment | Default |
|---|---|---|---|---|
| API key | `Client(api_key)` | `reatch.api_key` | `REATCH_API_KEY` | none: the first call raises `ConfigurationError`, naming the variable, before anything is sent |
| Base URL | `base_url` | `reatch.base_url` | `REATCH_BASE_URL` | `https://api.reatch.eu` |
| Timeout | `timeout` | | | 30 seconds per attempt |
| Retries | `max_retries` | | | 2 |

- The base URL is the API **origin**, optionally with a path prefix, **without the version**. The library always appends `/v1`, once. Trailing slashes are removed first, so `https://proxy.internal/reatch/` sends to `https://proxy.internal/reatch/v1/emails`. A base URL that already ends in `/v1` still gets `/v1` appended (`…/v1/v1/emails`), so leave the version out.
- The two variables are read when a client is created (for the module-level style: when a call is made), not when `reatch` is imported. The library reads no other re@ch variable; httpx, which carries the requests, honours the standard proxy and certificate variables (see [HTTP client and proxies](#http-client-and-proxies)).
- The mode (live or test) comes from the key prefix and changes no behaviour.

## Three ways to call the API

```python
import asyncio

import reatch

# 1. Module level: a default client built from reatch.api_key and reatch.base_url, else the
#    environment. Changing reatch.api_key takes effect on the next call.
reatch.api_key = "rch_live_…"  # optional: REATCH_API_KEY is read otherwise
sent = reatch.Emails.send(
    {
        "from": "Lena <lena@acme.eu>",
        "to": "jonas@example.de",
        "subject": "Your invoice",
        "html": "<p>Order 1042</p>",
    },
    options={"idempotency_key": "invoice-1042"},
)
print(sent["id"], sent["status"])

# 2. A client: several keys in one process, or settings of your own. `with` closes its connections.
with reatch.Client("rch_live_…", timeout=10.0, max_retries=3) as client:
    domain = client.domains.create({"name": "mail.acme.eu"})
    client.domains.verify(domain["id"])


# 3. The async client, for asyncio: the same methods, awaited.
async def main() -> None:
    async with reatch.AsyncClient() as aclient:
        email = await aclient.emails.get("0b5c9f9e-6b0a-4c1e-9a43-0d4cbbd1f9a7")
        print(email["status"], email["created_at"].isoformat())


asyncio.run(main())
```

The module-level names are `reatch.Emails`, `reatch.Batch`, `reatch.Domains`, `reatch.ApiKeys`, `reatch.Webhooks`, `reatch.Suppressions`, `reatch.Privacy` and `reatch.Usage`. On a client the same groups are attributes in snake_case: `emails` (with `attachments`, `recipients`, `events`), `batch`, `domains` (with `dns_setup`), `api_keys`, `webhooks` (with `deliveries`), `suppressions`, `privacy` and `usage`.

A method takes the path parameters first, positionally only (`client.emails.get("…")`, never `id=`), then one dict (the request body or the query), then the keyword-only `options` (`idempotency_key`, `timeout`, `max_retries`).

`AsyncClient` runs on asyncio; other event loops are not supported. Its waits between retries never block the event loop.

## Sending

```python
from datetime import UTC, datetime, timedelta

import reatch

client = reatch.Client()

sent = client.emails.send(
    {
        "from": "Lena <lena@acme.eu>",
        "to": ["jonas@example.de"],
        "subject": "Your invoice",
        "html": "<p>Thanks for your order.</p>",
        "tags": {"category": "invoice", "order_ref": "A-1042"},
        "scheduled_at": datetime.now(UTC) + timedelta(hours=1),
        "privacy": {"store_content": False},
    },
    options={"idempotency_key": "invoice-1042"},
)
print(sent["id"])

batch = client.batch.send(
    {
        "emails": [
            {
                "from": "Lena <lena@acme.eu>",
                "to": "jonas@example.de",
                "subject": "Your invoice",
                "html": "<p>Order 1042</p>",
            },
            {
                "from": "Lena <lena@acme.eu>",
                "to": "mia@example.at",
                "subject": "Your invoice",
                "html": "<p>Order 1043</p>",
            },
        ],
        "validation": "permissive",  # the valid emails are created; each invalid one gets its error in its place
    }
)
print(len(batch["data"]))
```

- Fields have the API's names (`reply_to`, `scheduled_at`), so a payload reads the same here as in the API reference. The keys of maps (`tags`, `headers`) are sent exactly as you wrote them.
- Date-times are returned as timezone-aware `datetime`s in UTC. You may pass an aware `datetime` or an RFC 3339 string (sent as is); a naive `datetime` raises `TypeError` before anything is sent.
- The dict you pass is never modified, so you can reuse it. Fields and enum values newer than this version of the library are passed through.

## Errors

Every method raises on failure, so a forgotten error check cannot look like a successful send. Every error is a `reatch.ReatchError`.

| Class | When |
|---|---|
| `InvalidRequestError` | `invalid_request_error`: the request was refused as sent (400, 413, 422, …) |
| `AuthenticationError` | `authentication_error`: the key is missing, invalid or revoked |
| `PermissionDeniedError` | `permission_error`: the key may not do this |
| `NotFoundError` | `not_found_error` |
| `ConflictError` | `conflict_error` |
| `RateLimitError` | `rate_limit_error`, with `retry_after` (seconds, or `None`) |
| `SendRateRestrictedError` | a `RateLimitError` with code `send_rate_restricted`, with `tier`, `window` and `limit` |
| `QuotaExceededError` | a `RateLimitError` with code `daily_quota_exceeded` or `monthly_quota_exceeded`, with `period` (`"daily"` or `"monthly"`); `retry_after` is always `None` |
| `APIError` | `api_error`, and a response that is not JSON (code `invalid_response`) |
| `APIConnectionError` | the network failed on every attempt |
| `APITimeoutError` | the last attempt timed out |
| `ConfigurationError` | a missing key or an invalid option, before anything is sent |
| `WebhookVerificationError` | `webhooks.verify` refused the message |
| `ReatchError` | an error `type` newer than this version of the library |

API errors carry `status`, `type`, `code`, `message`, `param`, `details`, `request_id`, `docs_url` and the response `headers`. Neither `str()` nor `repr()` of an error, a client or its settings contains the API key. Branch on `code`:

```python
import reatch
from reatch.types import EmailsSendParams

email: EmailsSendParams = {
    "from": "Lena <lena@acme.eu>",
    "to": "jonas@example.de",
    "subject": "Your invoice",
    "html": "<p>Order 1042</p>",
}


def queue_for_later(email: EmailsSendParams, delay: float) -> None:
    """Your own queue."""


try:
    reatch.Emails.send(email)
except reatch.SendRateRestrictedError as error:
    # A limit of your sending tier: frees up later, often in minutes or hours.
    queue_for_later(email, error.retry_after or 3600)
except reatch.RateLimitError as error:
    print(f"rate limited ({error.code}), retry after {error.retry_after} s")
except reatch.InvalidRequestError as error:
    if error.code != "parameter_invalid":
        raise
    print(f"invalid {error.param}: {error.message} (request {error.request_id})")
```

## Retries

A failed attempt is retried up to `max_retries` times (default 2) with exponential backoff and full jitter: a random wait between 0 and `min(8 s, 0.5 s × 2^attempt)`.

| Retried | Not retried |
|---|---|
| Network errors and per-attempt timeouts | Any other 4xx |
| `408` | `429 daily_quota_exceeded` and `monthly_quota_exceeded`: never, because waiting does not help |
| `409` with code `idempotency_request_in_progress` or `resource_locked` | `429 rate_limited` and `send_rate_restricted` with a `Retry-After` over 60 s: raised at once, with `retry_after` set |
| `429 rate_limited` and `429 send_rate_restricted`, only with a `Retry-After` of 60 s or less, or with none (then the backoff applies) | A `429` with any other code |
| `500`, `502`, `503`, `504` | Errors raised before sending (a missing key, an invalid option, a naive `datetime`) |

- When a retried response carries a `Retry-After` of 60 seconds or less (in seconds or as an HTTP date), the library waits that long instead of the backoff.
- The 60-second ceiling matters for `send_rate_restricted`: a sending-tier limit often frees up only minutes or hours later, and waiting that long would hang your own request. You get the typed error and decide (queue the email, show a message).
- `max_retries` and `timeout` can also be set per call, in `options`. With `AsyncClient` a call takes at most `(max_retries + 1) × timeout` plus the waits between attempts: each attempt is cut at `timeout`. With `Client` that bound is approximate, as a blocking call cannot be cut from outside: waiting for a pooled connection, connecting, every write and every read are each limited to `timeout`, and once the response headers are in, the attempt fails as soon as `timeout` has passed since it started. An attempt that stalls at several steps can therefore last a few times `timeout`, and a server that sends its response headers byte by byte can hold it longer.

## Idempotency

Every POST carries an `Idempotency-Key`. The library generates one (a UUIDv4) per call and sends the same key on every retry of that call, so a network failure after the API accepted an email never sends it twice. GET, PATCH and DELETE requests carry none: they are idempotent already.

Pass your own key, for example a business id, to deduplicate across processes and restarts; it is sent verbatim. When the API answers with the stored response of an earlier call with the same key, `idempotent_replayed` is `True` in the response metadata.

## Response metadata

Every method has a twin under `with_response` that returns `(data, meta)`: the HTTP status, the request id (quote it to support), the replay flag and every response header, including the rate-limit and quota headers.

```python
import reatch

client = reatch.Client()

data, meta = client.emails.with_response.send(
    {
        "from": "Lena <lena@acme.eu>",
        "to": "jonas@example.de",
        "subject": "Your invoice",
        "html": "<p>Order 1042</p>",
    },
    options={"idempotency_key": "invoice-1042"},
)
print(data["id"], meta.status, meta.request_id, meta.idempotent_replayed)
print(meta.headers.get("RateLimit-Remaining"))

email, meta = client.emails.with_response.get(data["id"])
print(email["last_event"], meta.request_id)
```

## Timeouts and cancellation

The timeout applies to each attempt (default 30 seconds); an attempt that times out is retried like a network error. With `AsyncClient`, cancelling the task (`task.cancel()`, `asyncio.timeout`) stops the call at once; it is not retried.

```python
import asyncio

import reatch


async def main() -> None:
    async with reatch.AsyncClient(timeout=10.0) as client:
        async with asyncio.timeout(2):  # cancels the call after 2 seconds, retries included
            page = await client.domains.list(
                {"limit": 10}, options={"timeout": 5.0, "max_retries": 0}
            )
        print(len(page.data))


asyncio.run(main())
```

## Pagination

A list method returns its first page, a `Page` (`data`, `has_more`, `next_cursor`, `prev_cursor`, `next_page()`). Iterating it walks every item of every page, requesting the next page when needed:

```python
import reatch
from reatch import Page
from reatch.types import Suppression

client = reatch.Client()

for email in client.emails.list({"last_event": "bounced", "limit": 100}):
    print(email["id"], email["to"])

page: Page[Suppression] | None = client.suppressions.list({"limit": 50})
while page is not None:
    print([suppression["reason"] for suppression in page.data])
    page = page.next_page()  # None after the last page
```

With `AsyncClient`, `await` the call for the first page (an `AsyncPage`, whose `next_page()` is awaited too), or `async for` over the call to walk every item:

```python
import asyncio

import reatch


async def main() -> None:
    async with reatch.AsyncClient() as client:
        async for email in client.emails.list({"status": "failed", "limit": 100}):
            print(email["id"])
        first = await client.domains.list({"limit": 10})
        print(len(first.data), first.has_more)


asyncio.run(main())
```

Each next page is requested with the cursor the API returned, unchanged, and the same filters.

## Webhooks

`reatch.Webhooks.verify` (also `client.webhooks.verify`) checks a webhook request locally, with no API call and no key: the [Standard Webhooks](https://www.standardwebhooks.com/) signature (HMAC-SHA256, compared in constant time; every `v1,` signature in the header is tried, so a secret rotation works) and the timestamp (within 5 minutes by default; `tolerance_seconds` changes it). It returns the typed event, or raises `WebhookVerificationError`.

- Pass the **raw body** exactly as received (`bytes`, `str`, `bytearray` or `memoryview`), never JSON that was parsed and serialised again.
- `headers` may be a dict or any headers object with a case-insensitive `.get`, such as Django's `request.headers` or the headers object of an ASGI framework.

Any framework: hand over the raw body and the headers.

```python
import os
from collections.abc import Mapping
from typing import cast

import reatch
from reatch.types import WebhookEventEmailBounced, WebhookEventEmailDelivered


def handle_webhook(body: bytes, headers: Mapping[str, str]) -> int:
    """Takes the raw request body and headers; returns the HTTP status to answer."""
    try:
        event = reatch.Webhooks.verify(
            payload=body, headers=headers, secret=os.environ["REATCH_WEBHOOK_SECRET"]
        )
    except reatch.WebhookVerificationError:
        return 400

    if event["type"] == "email.bounced":
        bounced = cast("WebhookEventEmailBounced", event)  # a checker cannot narrow on the type
        print(bounced["data"]["recipient"], bounced["data"]["bounce"]["type"])
    elif event["type"] == "email.delivered":
        delivered = cast("WebhookEventEmailDelivered", event)
        print(delivered["data"]["email_id"])
    else:
        # Keep a default branch: an event type newer than this version of the library is
        # returned (shaped as reatch.types.UnknownWebhookEvent), not refused.
        print("unhandled event", event["type"])
    return 204
```

In an async framework, read the body with the framework's own call (often `await request.body()`) and pass the bytes.

Django:

```python
import os

from django.http import HttpRequest, HttpResponse
from django.views.decorators.csrf import csrf_exempt

import reatch


@csrf_exempt  # the signature authenticates the request
def reatch_webhook(request: HttpRequest) -> HttpResponse:
    try:
        event = reatch.Webhooks.verify(
            payload=request.body,  # the raw bytes
            headers=request.headers,
            secret=os.environ["REATCH_WEBHOOK_SECRET"],
        )
    except reatch.WebhookVerificationError:
        return HttpResponse("invalid signature", status=400)
    if event["type"] == "email.complained":
        print(event["data"].get("recipient"))
    return HttpResponse(status=204)
```

The return type is `WebhookEvent | UnknownWebhookEvent`: the union of the event types this version knows, plus `UnknownWebhookEvent` (`id`, `type`, `created_at` and `data` as the plain dict that was sent) for an event type a newer API sends. Such an event still verifies and is returned, never refused; the payload is not validated against a schema, and fields the library does not know are kept. Because `UnknownWebhookEvent.type` is a plain `str`, a type checker does not narrow the union on `event["type"]`: `cast` to the event class you handle (as above), or read `event["data"]` as a dict. At run time `event["type"]` is exactly what was sent.

`REATCH_WEBHOOK_SECRET` is your own variable; the library does not read it.

## Django email backend

With the `reatch[django]` extra, Django's own mail functions send through re@ch. In `settings.py`:

```python
EMAIL_BACKEND = "reatch.django.EmailBackend"
# REATCH_API_KEY = "rch_live_…"  # optional: the REATCH_API_KEY variable is read otherwise
# REATCH_BASE_URL = "https://api.reatch.eu"  # optional, as REATCH_BASE_URL
```

Then send as usual:

```python
from django.core.mail import send_mail

send_mail(
    "Your invoice",
    "Thanks for your order.",
    "Lena <lena@acme.eu>",
    ["jonas@example.de"],
    html_message="<p>Thanks for your order.</p>",
)
```

- Each message is one `emails.send` call. The subject, body, `from_email`, `to`, `cc`, `bcc`, `reply_to`, `extra_headers` (a `From` or `Reply-To` header overrides the attribute), a `text/html` alternative (or a body with `content_subtype = "html"`) and the attachments (file tuples and MIME parts, sent base64; inline parts keep their `Content-ID`, and a part with a `Content-ID` but no filename is named after it, e.g. `logo@acme.eu.png`) are all sent. Lazy translation strings (`gettext_lazy`) are accepted wherever Django accepts them.
- Optional attributes of a message: `message.tags = {"category": "invoice"}` (a dict of strings) and `message.idempotency_key = "invoice-1042"` (a string).
- Nothing is dropped silently. A message the API cannot carry raises `ValueError`: an alternative other than `text/html` or a second HTML body, a body of another content subtype, no `to` recipient (a `cc`- or `bcc`-only message), `To` or `Cc` in `extra_headers`, an attachment with neither a filename nor a `Content-ID`, or with another disposition than `inline` or `attachment`, invalid `tags` or `idempotency_key`. An API failure raises the typed error of [Errors](#errors).
- `send_messages` returns the number of messages the API accepted. With `fail_silently=True` those errors are swallowed and the failed messages are not counted.
- `get_connection("reatch.django.EmailBackend", api_key=..., client=...)` takes a key or a ready `reatch.Client`; a client you pass is never closed by the backend.

## HTTP client and proxies

Without an `http_client`, the library builds its own httpx client with httpx's defaults, so the standard `HTTPS_PROXY`, `NO_PROXY` and `SSL_CERT_FILE` variables apply. To configure the connection yourself, pass your own `httpx.Client` (or `httpx.AsyncClient` to `AsyncClient`):

```python
import ssl

import httpx

import reatch

http = httpx.Client(
    proxy="http://proxy.internal:3128",
    verify=ssl.create_default_context(cafile="/etc/ssl/certs/corporate-ca.pem"),
)
client = reatch.Client(http_client=http)
print(client.usage.get()["plan"])
http.close()  # yours to close: the library never closes a client you pass
```

The library's own timeout and retries still apply on a client you pass.

## Typing

The package ships `py.typed`. Request params, responses and webhook events are `TypedDict`s with the API's field names, importable from `reatch.types` (`Email`, `EmailsSendParams`, `Domain`, `WebhookEvent`, `UnknownWebhookEvent`, …); `reatch.Page`, `reatch.AsyncPage`, `reatch.RequestOptions` and `reatch.ResponseMeta` are exported from `reatch`. Responses are plain dicts at run time, so they serialise to JSON as they are.

## Development

```sh
python -m pip install -r requirements-dev.txt -e .
python scripts/gen.py --check       # src/reatch/_generated matches the pinned API document (openapi/)
python scripts/unasync.py --check   # the sync code matches its derivation from the async source
ruff check . && ruff format --check .
mypy --strict src scripts conformance
pyright
pytest                              # tests/django runs when Django is installed
python -m build && python scripts/check_dist.py dist/*   # what the sdist and wheel ship
python scripts/check_readme.py      # the python examples of this README typecheck
python scripts/coverage.py          # every API operation has its method, and every method an operation
```

`python scripts/pin_openapi.py --from <api-v1.N tag>` pins a new API document; then `python scripts/gen.py` regenerates the types. The sync code (`src/reatch/_sync`, `tests/_sync`) is derived from the async source by `python scripts/unasync.py`; edit the `_async` files.

The conformance suite (`reatch-sdk-conformance`) drives `conformance/harness.py` through the scenarios that every re@ch SDK must pass, once per client. With both repositories side by side:

```sh
cd ../reatch-sdk-conformance && npm ci
REATCH_HARNESS_CLIENT=sync npx reatch-conformance run --harness "python ../reatch-python/conformance/harness.py"
REATCH_HARNESS_CLIENT=async npx reatch-conformance run --harness "python ../reatch-python/conformance/harness.py"
```

CI (`.github/workflows/ci.yml`) runs the checks on Python 3.11, 3.12, 3.13 and 3.14 (without Django), the Django tests on Python 3.11 with Django 5.2 and Python 3.14 with Django 6.0, and the conformance suite with both clients on Python 3.11 and 3.14. One more job runs the unit tests on Python 3.11 with httpx pinned to 0.27, the lowest version `pyproject.toml` allows. The conformance repository is checked out with the `CONFORMANCE_READ_TOKEN` secret (read access to it); without the secret the conformance jobs are skipped with a notice.

## Releasing

Releases are off until beta. `.github/workflows/release.yml` has two switches, both repository variables:

| Switch | Turns on |
|---|---|
| `RELEASE_ENABLED=true` | **release-please** on every push to `main`: it opens or updates a release pull request from the conventional commits (the version in `src/reatch/_version.py`, which `pyproject.toml` reads, and `CHANGELOG.md`), and creates the tag and GitHub release when that pull request is merged. |
| `PUBLISH_ENABLED=true` | **PyPI upload** of a version that has a GitHub release and is not on PyPI yet, in two jobs. **build** (read-only permissions) checks out the release tag `v<version>` (never a later commit of `main`, so a re-run cannot publish other code under a released version), runs every check, the Django tests and the full conformance suite with both clients on it, then builds the sdist and wheel, checks their contents and keeps them as a workflow artifact. **publish** (`id-token: write`) runs no project code: it installs `twine` and its dependencies from `requirements-publish.txt` (pinned with hashes, wheels only), downloads that artifact, checks it (name, version, not private), exchanges the job's OIDC token for a short-lived PyPI token and uploads with `twine`. Needs `RELEASE_ENABLED`, and the `CONFORMANCE_READ_TOKEN` secret: without it the build job fails instead of publishing. |

- **Token.** Opening release pull requests needs a `RELEASE_PLEASE_TOKEN` secret with permission to create pull requests (a fine-grained token for this repository with contents, pull requests and issues write access): the organisation does not let workflows open pull requests with their own token.
- **PyPI.** Publishing uses PyPI trusted publishing: no PyPI token is stored. The project lead adds the trusted publisher on pypi.org (for the `reatch` project, or as a pending publisher before the first upload): this repository's owner and name, the workflow `release.yml`, no environment.
- **First release.** `release-please-config.json` holds `"release-as": "0.1.0"`: the commits since the start would otherwise propose 0.2.0. Remove that line right after `v0.1.0` is released, or the next release pull request proposes 0.1.0 again.
- **Before the switches.** The project lead sets `RELEASE_PLEASE_TOKEN` (or opens the release pull request from a maintainer machine with `npx release-please@17.12.0 release-pr`), configures the trusted publisher, then sets `RELEASE_ENABLED` and `PUBLISH_ENABLED` to `true`. The `Private :: Do Not Upload` classifier is gone from `pyproject.toml` (PyPI refuses any upload that carries it); both jobs fail if it comes back.

## Licence

MIT, see [LICENSE](LICENSE).
