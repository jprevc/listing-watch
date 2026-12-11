"""
Mock HTTPS sessions and SMTP connections, which record what the Notificators send.
"""

from __future__ import annotations

from types import TracebackType

import requests

# pylint: disable=unused-argument


class HttpsSessionMock:
    """
    HTTPS Session mock class.
    """

    def __init__(self) -> None:
        self.simulated_messages: list[str] = []

    def post(self, url: str, data: dict[str, str], headers: dict[str, str]) -> None:
        self.simulated_messages.append(data["message"])


class NtfySessionMock:
    """
    HTTPS Session mock class for the ntfy notificator, whose 'post' call shape (raw bytes body,
    headers carrying title/priority/tags/click/auth info) differs from Pushover's form-encoded dict.
    """

    def __init__(self, status_code: int = 200) -> None:
        self.simulated_messages: list[str | bytes | None] = []
        self.simulated_headers: list[dict[str, str | bytes]] = []
        self.simulated_urls: list[str] = []
        self.simulated_auth: list[tuple[str, str] | None] = []
        self.status_code = status_code

    def post(
        self,
        url: str,
        data: bytes | None = None,
        headers: dict[str, str | bytes] | None = None,
        auth: tuple[str, str] | None = None,
    ) -> requests.Response:
        self.simulated_urls.append(url)
        self.simulated_messages.append(data.decode("utf-8") if isinstance(data, (bytes, bytearray)) else data)
        self.simulated_headers.append(headers or {})
        self.simulated_auth.append(auth)
        response = requests.Response()
        response.status_code = self.status_code
        return response


class SmtpMock:
    """
    SMTP mock class
    """

    def __init__(self) -> None:
        self.simulated_messages: list[bytes] = []

    def __enter__(self) -> SmtpMock:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        pass

    def ehlo(self) -> None:
        pass

    def starttls(self) -> None:
        pass

    def login(self, user: str, password: str) -> None:
        pass

    def sendmail(self, user: str, recipients: list[str], message: bytes) -> None:
        self.simulated_messages.append(message)
