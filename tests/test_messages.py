"""
Tests for rendering a Query's notification message.
"""

from __future__ import annotations

from listing_watch.messages import render_message


def test_message_has_the_query_header_once_then_a_block_per_item() -> None:
    items = [{"title": "a"}, {"title": "b"}]

    assert render_message("q1", items, "{title}") == "Query: q1\n\na\n\nb"


def test_a_field_the_item_lacks_renders_as_empty() -> None:
    items = [{"title": "a", "url": "https://example.com/a"}]

    message = render_message("q1", items, "Title: {title}\nURL: {url}\nPrice: {price}")

    assert message == "Query: q1\n\nTitle: a\nURL: https://example.com/a\nPrice:"


def test_query_is_available_as_a_placeholder() -> None:
    assert render_message("q1", [{"title": "a"}], "{query}: {title}") == "Query: q1\n\nq1: a"
