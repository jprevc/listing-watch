"""
Failing: alerts a Query's Notification Profiles once when the Query's crawl has failed on each of
its last few runs, and once more when a run's crawl succeeds again.
"""

from __future__ import annotations

import logging
from datetime import datetime

import sentry_sdk
from django.utils import timezone

from crawler_manager.models import CrawlRun, Query
from listing_watch import registry

logger = logging.getLogger(__name__)

# How many finished runs in a row, not counting cancelled ones, must fail for a Query to become Failing.
FAILING_AFTER = 3


def update_failing(query: Query, run: CrawlRun, *, crawl_error: Exception | None = None) -> None:
    """
    Updates whether the Query is Failing after its `run` finished (and was saved), sending the alert
    when it becomes Failing and the recovery message when it stops being Failing. `crawl_error` is the
    run's exception, if any; only its class is reported.
    """
    if run.status == CrawlRun.Status.FAILED:
        _on_failed(query, run, crawl_error)
    elif run.status == CrawlRun.Status.SUCCESS:
        _on_success(query, run)


def _on_failed(query: Query, run: CrawlRun, crawl_error: Exception | None) -> None:
    since = _streak_start(query)
    if since is None:
        return
    # Runs of the same Query can overlap (e.g. "Run now" during a scheduled run). Setting it in a
    # single conditional UPDATE means only one of them sends the alert.
    if not Query.objects.filter(pk=query.pk, failing_since__isnull=True).update(failing_since=since):
        return
    query.failing_since = since
    _report(query, crawl_error)
    _send(
        query,
        f"{query.name} is failing",
        f"The last {FAILING_AFTER} runs of {query.name} failed. It has been failing since {_format(since)}."
        f"\n\nLatest error:\n{run.error_message}",
    )


def _report(query: Query, crawl_error: Exception | None) -> None:
    """
    Logs one ERROR (an error-reporting event), grouped by Spider and error class so that Queries on one
    broken Spider are one issue. Nothing personal: no Query name, URL or search terms.
    """
    error_class = type(crawl_error).__name__ if crawl_error is not None else "unknown"
    with sentry_sdk.new_scope() as scope:
        scope.fingerprint = ["query-failing", query.spider_name, error_class]
        scope.set_tag("spider", query.spider_name)
        scope.set_tag("error_class", error_class)
        logger.error("A Query became Failing: Spider %s, latest error %s", query.spider_name, error_class)


def _on_success(query: Query, run: CrawlRun) -> None:
    since = Query.objects.filter(pk=query.pk).values_list("failing_since", flat=True).get()
    if since is None:
        return
    # As in `_on_failed`: matching on the value just read means only one overlapping run clears it.
    if not Query.objects.filter(pk=query.pk, failing_since=since).update(failing_since=None):
        return
    query.failing_since = None
    assert run.started_at is not None, "a finished run has started"
    _send(
        query,
        f"{query.name} is working again",
        f"{query.name} ran successfully at {_format(run.started_at)}, after failing since {_format(since)}.",
    )


def _streak_start(query: Query) -> datetime | None:
    """The `started_at` of the first failed run in the current streak, if it has reached FAILING_AFTER runs."""
    # Cancelled runs neither extend nor break the streak, and unfinished ones don't count yet. By when
    # runs finished, not started: overlapping runs can finish in a different order than they started.
    last_success = query.runs.filter(status=CrawlRun.Status.SUCCESS).order_by("-finished_at").first()
    streak = query.runs.filter(status=CrawlRun.Status.FAILED)
    if last_success is not None:
        streak = streak.filter(finished_at__gt=last_success.finished_at)
    started = list(streak.order_by("started_at").values_list("started_at", flat=True))
    return started[0] if len(started) >= FAILING_AFTER else None


def _send(query: Query, subject: str, message: str) -> None:
    for attachment in query.notification_configs.select_related("profile"):
        profile = attachment.profile
        if profile.unavailable_reason:
            continue
        # One Profile failing must not stop the others. Nothing retries: the Query's state stands either way.
        try:
            registry.installed().get_notificator(profile.notificator_name)(profile.config).send_text(subject, message)
        except Exception:  # pylint: disable=broad-except
            logger.exception("Notification Profile %s failed to send %r about %s", profile, subject, query)


def _format(moment: datetime) -> str:
    return timezone.localtime(moment).strftime("%Y-%m-%d %H:%M %Z")
