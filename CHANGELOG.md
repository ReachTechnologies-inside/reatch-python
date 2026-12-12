# Changelog

## [0.1.1](https://github.com/ReachTechnologies-inside/reatch-python/compare/v0.1.0...v0.1.1) (2026-12-12)


### Bug Fixes

* **webhooks:** verify's headers type accepts an overloaded get, such as Flask's request.headers ([eff0700](https://github.com/ReachTechnologies-inside/reatch-python/commit/eff070040447b375e3630340a4824a12ade09264))

## [0.1.0](https://github.com/ReachTechnologies-inside/reatch-python/releases/tag/v0.1.0) (2026-12-12)

First public release of `reatch`, the official Python library for the re@ch email API, generated from API document `api-v1.2`.

### Features

* Resources for the re@ch API v1: emails (single and batch), domains, API keys, webhooks and deliveries, suppressions, privacy and usage.
* A synchronous `Client`, an `AsyncClient` for asyncio and a module-level style, with the same methods; fully typed (mypy and pyright strict).
* Retries with backoff, idempotency keys, response metadata, timeouts, typed errors and auto-pagination.
* Webhook verification: `webhooks.verify()` returns `WebhookEvent | UnknownWebhookEvent`, and `reatch.known_event()` narrows it to the event types this version knows.
* A Django email backend (`pip install "reatch[django]"`).
* Python 3.11+, built on httpx.
