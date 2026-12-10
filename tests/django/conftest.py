# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Django settings for the backend tests; the whole directory is skipped without Django."""

# Django ships no type hints (and is not installed in the type-check job): strict checking of
# this file would only report its unknown types.
# pyright: basic
# Without Django (the checks job of CI) its imports cannot be resolved.
# pyright: reportMissingImports=false

from __future__ import annotations

import pytest

pytest.importorskip("django")

from django.conf import settings

import django

if not settings.configured:
    settings.configure(
        DEFAULT_FROM_EMAIL="noreply@acme.eu",
        EMAIL_BACKEND="reatch.django.EmailBackend",
        USE_TZ=True,
    )
    # The translation machinery (lazy strings) needs the app registry. Without Django (the checks
    # job of CI) pyright does not know django.setup().
    django.setup()  # pyright: ignore[reportAttributeAccessIssue]
