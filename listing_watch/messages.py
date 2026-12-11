"""
Renders the message a Query's new Items are notified with. The Core does this once per Query, so
Notificators only ever send text.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence


class _EmptyForMissing(dict[str, str]):
    """An item's fields for `str.format_map`, where a field the item lacks renders as empty."""

    def __missing__(self, key: str) -> str:
        return ""


def render_message(query_name: str, items: Sequence[Mapping[str, str]], message_format: str) -> str:
    """
    Renders a "Query: <name>" header, then each Item's block, separated by blank lines.

    :param query_name: Name of the Query. Also available to `message_format` as `{query}`.
    :param items: The Query's new Items. An Item only has to carry a title and a URL: a field in
        `message_format` it lacks renders as empty.
    :param message_format: Format each Item's block is rendered with.
    """
    blocks = [message_format.format_map(_EmptyForMissing({**item, "query": query_name})).rstrip() for item in items]
    return "\n\n".join([f"Query: {query_name}", *blocks])
