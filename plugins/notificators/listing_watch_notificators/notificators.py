"""
Email, Pushover and ntfy Notificators for Listing Watch.

Each one only sends text; the Core's `Notificator` base class renders Items into messages.
"""

from __future__ import annotations

import smtplib
from typing import cast

import requests

from listing_watch.config_field import ConfigField
from listing_watch.notificators import Notificator

_PUSHOVER_LIMIT = 1024


class EmailNotificator(Notificator):
    """
    Email notification implementation.

    This implementation uses gmail's SMTP server to send notifications as emails to users.

    This implementation requires user credentials (email address and password). To avoid storing your
    password in system variables, it is advised to generate a special password to be used only
    for this application. This can be done here:

    https://myaccount.google.com/apppasswords
    """

    name = "email"
    config_fields = (
        ConfigField(key="email_user", label="Email address", required=True),
        ConfigField(key="email_password", label="Email password", required=True, secret=True),
        ConfigField(key="recipients", label="Recipients (comma-separated email addresses)", required=True),
    )

    def __init__(self, configuration: dict[str, str | bool]) -> None:
        """Reads the SMTP credentials and the recipient list from the Notificator's configuration."""
        super().__init__(configuration)
        self._email_user = cast(str, self.configuration["email_user"])
        self._email_password = cast(str, self.configuration["email_password"])
        recipients = cast(str, self.configuration["recipients"])

        self.recipients = recipients.split(",")

    @staticmethod
    def _get_smtp_session() -> smtplib.SMTP:
        """
        Returns Gmail SMTP session handle.

        :return: Gmail SMTP session handle.
        """
        return smtplib.SMTP("smtp.gmail.com", 587)

    def send_text(self, subject: str, message: str) -> None:
        """
        Sends email message.

        :param subject: Subject of email.
        :param message: Email message content.
        """
        with self._get_smtp_session() as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()

            smtp.login(user=self._email_user, password=self._email_password)

            email_text = f"Subject: {subject}\n\n{message}"

            smtp.sendmail(
                self._email_user,
                self.recipients,
                email_text.encode("utf8"),
            )


class PushoverNotificator(Notificator):
    """
    Pushover notification implementation.

    This implementation uses Pushover (https://pushover.net/) to send push notifications to the
    recipients' mobile phones.

    Pushover API token can be generated here:
    https://pushover.net/apps/build
    """

    name = "pushover"
    config_fields = (
        ConfigField(key="app_token", label="Pushover app token", required=True, secret=True),
        ConfigField(key="recipients", label="Recipients (comma-separated Pushover user keys)", required=True),
    )

    @staticmethod
    def _open_session() -> requests.Session:
        """
        Opens HTTPS session.

        :return: HTTPS session handle.
        """
        return requests.Session()

    def send_text(self, subject: str, message: str) -> None:
        """
        Sends a pushover notification, split into several if it exceeds Pushover's limit.

        :param subject: Subject of push notification.
        :param message: Push notification message.
        """
        for part in self._split_message(message):
            self._post_message(subject, part, url=None)

    @staticmethod
    def _split_message(message: str) -> list[str]:
        """
        Splits a message into parts of at most 1024 characters (Pushover's limit).

        The message is split at blank lines between blocks, packing blocks greedily. Each part
        is a standalone push notification, so it starts with the "Query: ..." header of the
        Query active where it begins; a new Query always starts a new part. A single block longer than the limit is cut.

        :param message: Full message.
        :return: Message parts.
        """
        if len(message) <= _PUSHOVER_LIMIT:
            return [message]

        parts: list[str] = []
        current = ""
        header: str | None = None
        has_body = False  # whether `current` holds more than just a Query header
        for block in message.split("\n\n"):
            is_header = block.startswith("Query: ")
            if is_header:
                header = block
            candidate = f"{current}\n\n{block}" if current else block
            if has_body and (is_header or len(candidate) > _PUSHOVER_LIMIT):
                parts.append(current[:_PUSHOVER_LIMIT])
                current = block if is_header or header is None else f"{header}\n\n{block}"
                has_body = not is_header and header is not None
            else:
                current = candidate
                has_body = has_body or not is_header
        parts.append(current[:_PUSHOVER_LIMIT])
        return parts

    def _post_message(self, subject: str, message: str, *, url: str | None) -> None:
        """
        Sends the message to each recipient through the Pushover API; returns nothing.

        :param subject: The notification title.
        :param message: The notification body.
        :param url: A link attached to the notification, or ``None`` for no link.
        """
        session = self._open_session()
        recipients = cast(str, self.configuration["recipients"]).split(",")

        for user_key in recipients:
            payload = {
                "token": self.configuration["app_token"],
                "user": user_key,
                "title": subject,
                "message": message,
            }
            if url:
                payload["url"] = url

            session.post(
                "https://api.pushover.net/1/messages.json",
                data=payload,
                headers={"User-Agent": "Python"},
            )


class NtfyNotificator(Notificator):
    """
    ntfy (https://ntfy.sh/) push notification implementation.

    Works with the public ntfy.sh service or a self-hosted ntfy server. Configure the topic to
    publish to; optionally a custom server, priority, tags, and authentication (either a bearer
    token or username/password).
    """

    name = "ntfy"
    config_fields = (
        ConfigField(key="topic", label="Topic", required=True),
        ConfigField(key="server", label="Server URL", default="https://ntfy.sh"),
        ConfigField(
            key="priority",
            label="Priority",
            help_text=(
                "How urgently ntfy delivers/displays the notification: min, low, default, high, or "
                "urgent (or 1-5). Leave blank for default. urgent/5 bypasses silent mode on some devices."
            ),
        ),
        ConfigField(
            key="tags",
            label="Tags (comma-separated)",
            help_text=(
                "Comma-separated labels. A tag matching a known emoji short name (e.g. warning, "
                "rotating_light, white_check_mark) is shown as an emoji prefix; other tags are shown as "
                "plain text tags."
            ),
        ),
        ConfigField(
            key="token",
            label="Auth token",
            secret=True,
            help_text=(
                "Only needed if your topic requires authentication. Use either this access token or the "
                "username and password below, not both. Leave the token, username and password blank for "
                "an unauthenticated topic on public ntfy.sh."
            ),
        ),
        ConfigField(key="username", label="Username"),
        ConfigField(key="password", label="Password", secret=True),
    )

    @staticmethod
    def _open_session() -> requests.Session:
        """
        Opens HTTPS session.

        :return: HTTPS session handle.
        """
        return requests.Session()

    def send_text(self, subject: str, message: str) -> None:
        """
        Sends an ntfy notification.

        :param subject: Subject of push notification.
        :param message: Push notification message.
        """
        self._post_message(subject, message, url=None)

    def _post_message(self, subject: str, message: str, *, url: str | None) -> None:
        """
        Publishes the message to the ntfy topic; returns nothing.

        :param subject: The notification title.
        :param message: The notification body.
        :param url: A link opened when the notification is clicked, or ``None`` for no link.
        :raises requests.HTTPError: When the server rejects the publish.
        """
        session = self._open_session()
        server = cast(str, self.configuration.get("server", "https://ntfy.sh"))
        topic = cast(str, self.configuration["topic"])

        # HTTP header values passed as `str` are encoded 'latin-1' by the underlying
        # http.client/urllib3, which raises UnicodeEncodeError for any character outside that
        # range (e.g. 'Ž' in a Slovenian query/item title). Encoding to UTF-8 bytes up front
        # sidesteps that: bytes header values are sent as-is, and ntfy expects UTF-8 anyway.
        headers: dict[str, str | bytes] = {"Title": subject.encode("utf-8")}

        priority = self.configuration.get("priority")
        if priority:
            headers["Priority"] = str(priority)

        tags = self.configuration.get("tags")
        if tags:
            headers["Tags"] = cast(str, tags).encode("utf-8")

        if url:
            headers["Click"] = url.encode("utf-8")

        auth = None
        token = self.configuration.get("token")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        elif self.configuration.get("username") and self.configuration.get("password"):
            auth = (cast(str, self.configuration["username"]), cast(str, self.configuration["password"]))

        response = session.post(
            f"{server.rstrip('/')}/{topic}",
            data=message.encode("utf-8"),
            headers=headers,
            auth=auth,
        )
        # requests doesn't raise for HTTP error responses on its own -- without this, a rejected
        # publish (bad/expired token, unknown topic, server error, ...) looks identical to a
        # successful one: the crawl run gets marked SUCCESS with no error, silently swallowing a
        # real delivery failure. Raising surfaces it through send_notifications' existing
        # per-notificator error aggregation instead.
        response.raise_for_status()
