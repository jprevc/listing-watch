"""Tests that error reporting stays off without a DSN and sends only errors when it has one."""

import logging
from collections.abc import Iterator

import pytest
import sentry_sdk
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from webui.error_reporting import init_error_reporting


class _Capture(Transport):
    events: list[dict] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        for item in envelope.items:
            if item.headers.get("type") == "event":
                payload = item.payload.json
                assert payload is not None
                self.events.append(payload)


@pytest.fixture(name="events")
def events_fixture(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[dict]]:
    """Yields the events sent to a test transport once error reporting is initialised."""
    _Capture.events = []
    monkeypatch.setenv("SENTRY_DSN", "https://key@example.invalid/1")
    assert init_error_reporting(transport=_Capture())
    yield _Capture.events
    sentry_sdk.get_client().close()
    sentry_sdk.init(dsn="")  # back to a disabled client (an empty dsn ignores the env)


def test_does_not_initialise_without_a_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    """Error reporting stays off when `SENTRY_DSN` is unset."""
    calls: list[tuple] = []
    monkeypatch.setattr(sentry_sdk, "init", lambda *a, **k: calls.append((a, k)))
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert init_error_reporting() is False
    assert not calls


def test_empty_dsn_does_not_initialise(monkeypatch: pytest.MonkeyPatch) -> None:
    """Error reporting stays off when `SENTRY_DSN` is empty."""
    monkeypatch.setattr(sentry_sdk, "init", lambda *a, **k: pytest.fail("initialised"))
    monkeypatch.setenv("SENTRY_DSN", "")
    assert init_error_reporting() is False


def test_only_errors_become_events_and_options_come_from_the_environment(
    events: list[dict], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only error logs become events, with options read from the environment."""
    logger = logging.getLogger("x")
    logger.warning("just a warning")
    logger.error("an error")
    sentry_sdk.flush()
    assert [event["message"] if "message" in event else event["logentry"]["message"] for event in events] == ["an error"]
    options = sentry_sdk.get_client().options
    assert options["environment"] == "production"
    assert options["send_default_pii"] is False
    assert options["include_local_variables"] is False
    assert options["max_request_body_size"] == "never"
