"""
Mock HTTPS sessions and SMTP connections, which record what the Notificators send.
"""

from __future__ import annotations

from typing import Any

import requests

# pylint: disable=unused-argument


class HttpsSessionMock:
    """
    HTTPS Session mock class.
    """

    def __init__(self) -> None:
        self.simulated_messages: list[Any] = []

    def post(self, url: str, data: dict[str, str], headers: Any) -> None:
        self.simulated_messages.append(data["message"])


class NtfySessionMock:
    """
    HTTPS Session mock class for the ntfy notificator, whose 'post' call shape (raw bytes body,
    headers carrying title/priority/tags/click/auth info) differs from Pushover's form-encoded dict.
    """

    def __init__(self, status_code: int = 200) -> None:
        self.simulated_messages: list[Any] = []
        self.simulated_headers: list[Any] = []
        self.simulated_urls: list[str] = []
        self.simulated_auth: list[Any] = []
        self.status_code = status_code

    def post(self, url: str, data: Any = None, headers: Any = None, auth: Any = None) -> requests.Response:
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
        self.simulated_messages: list[Any] = []

    def __enter__(self) -> SmtpMock:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        pass

    def ehlo(self) -> None:
        pass

    def starttls(self) -> None:
        pass

    def login(self, user: str, password: str) -> None:
        pass

    def sendmail(self, user: str, recipients: Any, message: Any) -> None:
        self.simulated_messages.append(message)
