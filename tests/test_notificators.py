"""
Contains tests for Notificator classes.
"""
from __future__ import annotations

import pytest
import requests

from listing_watch.notificators import Notificator
from listing_watch_notificators import notificators
from tests.mocks import HttpsSessionMock, NtfySessionMock, SmtpMock


@pytest.fixture(name="session_mock")
def session_mock_fixture() -> HttpsSessionMock:
    return HttpsSessionMock()


@pytest.fixture(name="pushover_notificator")
def pushover_notificator_fixture(session_mock: HttpsSessionMock, monkeypatch) -> notificators.PushoverNotificator:
    config = {"app_token": "app_token", "recipients": "user_key_1"}

    pushover = notificators.PushoverNotificator(config)

    monkeypatch.setattr(pushover, "_open_session", lambda: session_mock)

    return pushover


def test_send_text(
    pushover_notificator: notificators.PushoverNotificator,
    session_mock: HttpsSessionMock,
) -> None:
    """
    Test that 'send_text' method correctly creates message text for a pushover notification.
    """
    pushover_notificator.send_text("test_subject", "test_message")
    assert session_mock.simulated_messages[0] == "test_message"


@pytest.fixture(name="smtp_mock")
def smtp_mock_fixture() -> SmtpMock:
    return SmtpMock()


@pytest.fixture(name="email_notificator")
def email_notificator_fixture(smtp_mock: SmtpMock, monkeypatch) -> notificators.EmailNotificator:
    configuration = {
        "recipients": "user_key_1",
        "email_user": "test_email_user",
        "email_password": "test_email_pass",
    }

    email = notificators.EmailNotificator(configuration)

    monkeypatch.setattr(email, "_get_smtp_session", lambda: smtp_mock)

    return email


def test_send_email_text(email_notificator: notificators.EmailNotificator, smtp_mock: SmtpMock):
    """
    Test that 'send_text' method correctly creates message text for email.
    """
    email_notificator.send_text("test_subject", "test_message")
    assert smtp_mock.simulated_messages[0] == b"Subject: test_subject\n\ntest_message"


@pytest.fixture(name="ntfy_session_mock")
def ntfy_session_mock_fixture() -> NtfySessionMock:
    return NtfySessionMock()


def _make_ntfy_notificator(session_mock: NtfySessionMock, monkeypatch, **config_overrides):
    config = {"topic": "test_topic", **config_overrides}
    ntfy = notificators.NtfyNotificator(config)
    monkeypatch.setattr(ntfy, "_open_session", lambda: session_mock)
    return ntfy


def test_ntfy_send_text(ntfy_session_mock: NtfySessionMock, monkeypatch) -> None:
    ntfy = _make_ntfy_notificator(ntfy_session_mock, monkeypatch)
    ntfy.send_text("test_subject", "test_message")

    assert ntfy_session_mock.simulated_messages[0] == "test_message"
    assert ntfy_session_mock.simulated_headers[0]["Title"] == b"test_subject"


def test_ntfy_send_text_with_non_latin1_subject(ntfy_session_mock: NtfySessionMock, monkeypatch) -> None:
    # Regression test: a `str` header value is encoded 'latin-1' by the underlying http.client,
    # which raises UnicodeEncodeError for a character like 'Ž' (U+017D, outside Latin-1) -- e.g. a
    # Slovenian query/item title. The notificator must UTF-8-encode header values itself instead.
    ntfy = _make_ntfy_notificator(ntfy_session_mock, monkeypatch)
    ntfy.send_text("Ženske, ki tečejo z volkovi", "test_message")

    assert ntfy_session_mock.simulated_headers[0]["Title"] == "Ženske, ki tečejo z volkovi".encode("utf-8")


def test_ntfy_send_text_raises_on_rejected_publish(monkeypatch) -> None:
    # Regression test: requests doesn't raise for HTTP error responses on its own, so a rejected
    # publish (e.g. an invalid/expired ntfy auth token, 401) looked identical to a successful one
    # -- the crawl run was marked SUCCESS with no error, silently swallowing a real delivery
    # failure that only ntfy.sh's own response body ever revealed.
    session_mock = NtfySessionMock(status_code=401)
    ntfy = _make_ntfy_notificator(session_mock, monkeypatch)

    with pytest.raises(requests.HTTPError):
        ntfy.send_text("subject", "message")


def test_ntfy_default_server_used_in_url(ntfy_session_mock: NtfySessionMock, monkeypatch) -> None:
    ntfy = _make_ntfy_notificator(ntfy_session_mock, monkeypatch)
    ntfy.send_text("subject", "message")

    assert ntfy_session_mock.simulated_urls[0] == "https://ntfy.sh/test_topic"


def test_ntfy_custom_server_used_in_url(ntfy_session_mock: NtfySessionMock, monkeypatch) -> None:
    ntfy = _make_ntfy_notificator(ntfy_session_mock, monkeypatch, server="https://ntfy.example.com/")
    ntfy.send_text("subject", "message")

    assert ntfy_session_mock.simulated_urls[0] == "https://ntfy.example.com/test_topic"


def test_ntfy_priority_and_tags_set_headers(ntfy_session_mock: NtfySessionMock, monkeypatch) -> None:
    ntfy = _make_ntfy_notificator(ntfy_session_mock, monkeypatch, priority="high", tags="warning,skull")
    ntfy.send_text("subject", "message")

    assert ntfy_session_mock.simulated_headers[0]["Priority"] == "high"
    assert ntfy_session_mock.simulated_headers[0]["Tags"] == b"warning,skull"


def test_ntfy_token_sets_authorization_header(ntfy_session_mock: NtfySessionMock, monkeypatch) -> None:
    ntfy = _make_ntfy_notificator(ntfy_session_mock, monkeypatch, token="secret_token")
    ntfy.send_text("subject", "message")

    assert ntfy_session_mock.simulated_headers[0]["Authorization"] == "Bearer secret_token"
    assert ntfy_session_mock.simulated_auth[0] is None


def test_ntfy_username_password_sets_basic_auth(ntfy_session_mock: NtfySessionMock, monkeypatch) -> None:
    ntfy = _make_ntfy_notificator(ntfy_session_mock, monkeypatch, username="user", password="pass")
    ntfy.send_text("subject", "message")

    assert ntfy_session_mock.simulated_auth[0] == ("user", "pass")
    assert "Authorization" not in ntfy_session_mock.simulated_headers[0]


def test_send_items_shows_query_header_once_per_group(
    email_notificator: notificators.EmailNotificator, smtp_mock: SmtpMock
) -> None:
    """
    'send_items' (combined, non-separate mode) should print "Query: ..." once at the start of
    each run of same-query items, not once per item, and separate items with a blank line.
    """
    items = [
        {"query": "q1", "title": "a"},
        {"query": "q1", "title": "b"},
        {"query": "q2", "title": "c"},
    ]
    email_notificator.send_items("subject", items, "{title}")

    assert smtp_mock.simulated_messages[0] == (
        b"Subject: subject\n\nQuery: q1\n\na\n\nb\n\nQuery: q2\n\nc"
    )


def test_pushover_send_items_repeats_header_when_split_mid_query(
    pushover_notificator: notificators.PushoverNotificator, session_mock: HttpsSessionMock
) -> None:
    """
    When Pushover's 1024-char limit splits two same-query items across separate messages, the
    second message must still carry its own "Query: ..." header even though the query didn't
    change -- it's a standalone push notification with no visible link to the first message.
    """
    items = [
        {"query": "q1", "data": "a" * 600},
        {"query": "q1", "data": "b" * 600},
    ]
    pushover_notificator.send_items("subject", items, "{data}")

    assert len(session_mock.simulated_messages) == 2
    assert session_mock.simulated_messages[0] == f"Query: q1\n\n{'a' * 600}"
    assert session_mock.simulated_messages[1] == f"Query: q1\n\n{'b' * 600}"


@pytest.mark.parametrize(
    ("notificator", "expected"),
    [
        (
            notificators.EmailNotificator,
            [
                ("email_user", "Email address", True, False, None),
                ("email_password", "Email password", True, True, None),
                ("recipients", "Recipients (comma-separated email addresses)", True, False, None),
            ],
        ),
        (
            notificators.PushoverNotificator,
            [
                ("app_token", "Pushover app token", True, True, None),
                ("recipients", "Recipients (comma-separated Pushover user keys)", True, False, None),
            ],
        ),
        (
            notificators.NtfyNotificator,
            [
                ("topic", "Topic", True, False, None),
                ("server", "Server URL", False, False, "https://ntfy.sh"),
                ("priority", "Priority", False, False, None),
                ("tags", "Tags (comma-separated)", False, False, None),
                ("token", "Auth token", False, True, None),
                ("username", "Username", False, False, None),
                ("password", "Password", False, True, None),
            ],
        ),
    ],
)
def test_notificators_declare_their_config_fields(
    notificator: type[Notificator], expected: list[tuple[str, str, bool, bool, str | None]]
) -> None:
    """
    Test that each Notificator declares the config keys, labels, required/secret rules and defaults
    its stored Notification Profiles already use.

    :param notificator: Notificator class under test.
    :param expected: (key, label, required, secret, default) of each declared Config Field, in order.
    """
    declared = [(f.key, f.label, f.required, f.secret, f.default) for f in notificator.config_fields]
    assert declared == expected


def test_send_items_renders_a_field_the_item_lacks_as_empty(
    email_notificator: notificators.EmailNotificator, smtp_mock: SmtpMock
) -> None:
    """
    An Item only has to carry a title and a URL, so a message format naming another field (e.g.
    the default format's `{price}`) must still render when the item doesn't have it.
    """
    items = [{"query": "q1", "title": "a", "url": "https://example.com/a"}]
    email_notificator.send_items("subject", items, "Title: {title}\nURL: {url}\nPrice: {price}")

    assert smtp_mock.simulated_messages[0] == (
        b"Subject: subject\n\nQuery: q1\n\nTitle: a\nURL: https://example.com/a\nPrice:"
    )


def test_pushover_send_text_splits_long_message_and_repeats_query_header(
    pushover_notificator: notificators.PushoverNotificator, session_mock: HttpsSessionMock
) -> None:
    """
    A Query's message longer than Pushover's 1024-char limit is split at the blank lines between
    Item blocks, and each part carries its own "Query: ..." header.
    """
    message = f"Query: q1\n\n{'a' * 600}\n\n{'b' * 600}"
    pushover_notificator.send_text("subject", message)

    assert session_mock.simulated_messages == [f"Query: q1\n\n{'a' * 600}", f"Query: q1\n\n{'b' * 600}"]
