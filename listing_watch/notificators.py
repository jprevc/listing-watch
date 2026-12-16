"""
The Notificator base class. Plugins provide the implementations (see the `listing-watch-notificators` Plugin).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from listing_watch.config_field import ConfigField


class Notificator(ABC):
    """
    Notificator base class. This class is meant to be subclassed for each implementation of different notification
    options.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Returns the name this Notificator is registered and chosen by."""

    # The settings this Notificator needs from the user. The Core renders them as the Notification
    # Profile form and stores the entered values in `configuration`, under each field's key.
    config_fields: Sequence[ConfigField] = ()

    def __init__(self, configuration: dict[str, str | bool]):
        """Keeps the user's `configuration`: the values entered for each of `config_fields`."""
        self.configuration = configuration

    @abstractmethod
    def send_text(self, subject: str, message: str) -> None:
        """
        Sends notification.

        :param subject: Subject (title) of notification.
        :param message: Message content.
        """
