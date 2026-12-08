"""
Error reporting to a Sentry-compatible server (e.g. GlitchTip), enabled only when `SENTRY_DSN` is set.
"""

from __future__ import annotations

import logging
import os
from importlib import metadata
from typing import Any

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration


def _release() -> str | None:
    if release := os.environ.get("SENTRY_RELEASE"):
        return release
    try:
        return metadata.version("listing-watch")
    except metadata.PackageNotFoundError:
        return None


def _drop_app_log_breadcrumbs(crumb: dict[str, Any], _hint: dict[str, Any]) -> dict[str, Any] | None:
    """Our own log lines name Queries (personal), so they must not ride along on events as breadcrumbs."""
    if str(crumb.get("category", "")).startswith("crawler_manager"):
        return None
    return crumb


def init_error_reporting(**overrides: Any) -> bool:
    """Initialises the SDK when `SENTRY_DSN` is non-empty. Returns whether it did."""
    dsn = os.environ.get("SENTRY_DSN", "")
    if not dsn:
        return False
    options: dict[str, Any] = {
        "dsn": dsn,
        "environment": os.environ.get("SENTRY_ENVIRONMENT") or "production",
        "release": _release(),
        "send_default_pii": False,
        "include_local_variables": False,
        "max_request_body_size": "never",
        "traces_sample_rate": 0,
        "before_breadcrumb": _drop_app_log_breadcrumbs,
        # Breadcrumbs from INFO up, but only ERROR logs become events.
        "integrations": [LoggingIntegration(level=logging.INFO, event_level=logging.ERROR)],
    }
    options.update(overrides)
    sentry_sdk.init(**options)
    return True
