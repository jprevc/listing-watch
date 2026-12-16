"""
Database models backing the web UI: user-configured queries (which URL to crawl with which
spider, on which schedule, with which notifications), plus the found items and run history
that replace the old JSON-file cache.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from crawler_manager import schedule_utils
from crawler_manager.registry import (
    available_notificator_choices,
    available_spider_choices,
    notificator_unavailable_reason,
    spider_unavailable_reason,
)

DEFAULT_MESSAGE_BODY_FORMAT = "Title: {title}\nURL: {url}\nPrice: {price}"


class Query(models.Model):
    """A single crawl target: a name + URL to run through a given spider, on an optional schedule."""

    class ScheduleMode(models.TextChoices):
        """How a Query is scheduled: not at all, every N minutes/hours/days, or by a cron expression."""
        MANUAL = "manual", "Manual only"
        SIMPLE = "simple", "Every N minutes/hours/days"
        ADVANCED = "advanced", "Custom cron expression"

    # Nullable/SET_NULL (like the query/run FKs below) rather than required: a query is always
    # created with an owner by the view layer, but deleting that User account shouldn't cascade
    # into deleting their queries -- it should just orphan them (visible only to staff).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="queries"
    )
    name = models.CharField(max_length=255, help_text="Query name, passed to the spider (e.g. used in messages).")
    spider_name = models.CharField(max_length=64, choices=available_spider_choices)
    url = models.URLField(max_length=2000)
    spider_config = models.JSONField(
        default=dict, blank=True, help_text="Values for the Config Fields the Spider declares, keyed by field key."
    )
    schedule_mode = models.CharField(max_length=16, choices=ScheduleMode.choices, default=ScheduleMode.SIMPLE)
    interval_value = models.PositiveIntegerField(
        null=True, blank=True, help_text="Used when schedule_mode is 'simple'."
    )
    interval_unit = models.CharField(
        max_length=16, choices=schedule_utils.UNIT_CHOICES, blank=True, help_text="Used when schedule_mode is 'simple'."
    )
    cron_schedule = models.CharField(
        max_length=64,
        blank=True,
        help_text=(
            "Standard 5-field crontab expression (e.g. '*/15 * * * *'). Only used directly when "
            "schedule_mode is 'advanced' -- otherwise it's derived automatically from "
            "interval_value/interval_unit, or left blank for manual-only."
        ),
    )
    max_pages = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text=(
            "Max pagination pages to crawl on runs after the first (only applies to spiders that "
            "paginate). The first successful run for a query always crawls every page, to build "
            "up the full result history. Leave blank for unlimited on every run."
        ),
    )
    is_active = models.BooleanField(default=True)
    # Set while the Query is Failing: the `started_at` of the first failed run in the current streak
    # (see crawler_manager.failing).
    failing_since = models.DateTimeField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Query names are unique per user and Spider; Queries are listed by Spider, then name."""
        unique_together = [("user", "spider_name", "name")]
        ordering = ["spider_name", "name"]

    def __str__(self) -> str:
        """Returns "spider/name"."""
        return f"{self.spider_name}/{self.name}"

    def save(self, *args, **kwargs) -> None:
        """Saves the Query, deriving its cron schedule from its schedule mode."""
        # cron_schedule is the only thing scheduling.py reads, so it's kept derived here rather
        # than in the form: any code path that saves a Query (form, admin, shell, management
        # commands) gets a consistent, up-to-date crontab expression.
        if self.schedule_mode == self.ScheduleMode.MANUAL:
            self.cron_schedule = ""
        elif self.schedule_mode == self.ScheduleMode.SIMPLE and self.interval_value and self.interval_unit:
            self.cron_schedule = schedule_utils.to_cron(self.interval_value, self.interval_unit)
        # ADVANCED (or an incomplete SIMPLE row pending form validation): cron_schedule is left
        # as whatever was explicitly set.
        super().save(*args, **kwargs)

    @property
    def unavailable_reason(self) -> str:
        """
        Why this Query is Unavailable (no installed Plugin provides its Spider), or "" if it isn't.
        An Unavailable Query is kept, with its runs and Items, but can't be edited, and its runs fail.
        """
        return spider_unavailable_reason(self.spider_name)

    @property
    def schedule_display(self) -> str:
        """Human-readable schedule summary for list/admin views."""
        if self.schedule_mode == self.ScheduleMode.MANUAL:
            return "Manual only"
        if self.schedule_mode == self.ScheduleMode.SIMPLE and self.interval_value and self.interval_unit:
            unit = self.interval_unit if self.interval_value != 1 else self.interval_unit.rstrip("s")
            return f"Every {self.interval_value} {unit}"
        return self.cron_schedule or "Manual only"


class NotificationProfile(models.Model):
    """
    A reusable, named notificator (email/pushover/ntfy/...) configuration owned by one user, so
    the same credentials/topic don't need to be re-entered on every query that wants to use them.
    """

    # Nullable/SET_NULL, matching Query/CrawlRun/FoundItem above: deleting the owning User
    # shouldn't cascade into deleting their profiles.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="notification_profiles"
    )
    name = models.CharField(max_length=255)
    notificator_name = models.CharField(max_length=64, choices=available_notificator_choices)
    config = models.JSONField(
        default=dict, blank=True, help_text="Notificator-specific configuration, e.g. topic, token, recipients."
    )
    is_default = models.BooleanField(
        default=False, help_text="Auto-attached (pre-selected) when this user adds a new query."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Profile names are unique per user, and a user has one default Profile per Notificator."""
        unique_together = [("user", "name")]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "notificator_name"],
                condition=models.Q(is_default=True),
                name="unique_default_profile_per_user_and_type",
            ),
        ]
        ordering = ["notificator_name", "name"]

    def __str__(self) -> str:
        """Returns "name (notificator)"."""
        return f"{self.name} ({self.notificator_name})"

    @property
    def unavailable_reason(self) -> str:
        """
        Why this Profile is Unavailable (no installed Plugin provides its Notificator), or "" if it isn't.
        An Unavailable Profile is kept, with its config, but can't be edited or tested, and it's skipped when
        sending: its Deliveries stay pending (see ADR-0002).
        """
        return notificator_unavailable_reason(self.notificator_name)

    def save(self, *args, **kwargs) -> None:
        """Saves the Profile; making it the default clears the default flag of the Profile that held it."""
        # Setting a profile as the default for its (user, notificator_name) silently replaces
        # whichever profile held that title before, rather than erroring -- this must run BEFORE
        # super().save() so the old default is cleared first: the unique constraint above is
        # checked immediately (not deferred), so saving self as the new default while the old one
        # still holds it would violate the constraint if done in the other order.
        if self.is_default:
            NotificationProfile.objects.filter(
                user=self.user, notificator_name=self.notificator_name, is_default=True
            ).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)


class QueryNotificationConfig(models.Model):
    """Attaches one reusable NotificationProfile to a Query, with a query-specific message format."""

    query = models.ForeignKey(Query, related_name="notification_configs", on_delete=models.CASCADE)
    # PROTECT: silently dropping a live query's notification channel because someone deleted the
    # underlying profile elsewhere would be a surprising, easy-to-miss failure mode -- deletion is
    # blocked (see views.profile_delete) until the profile is detached from every query using it.
    profile = models.ForeignKey(NotificationProfile, related_name="query_attachments", on_delete=models.PROTECT)
    message_body_format = models.TextField(default=DEFAULT_MESSAGE_BODY_FORMAT, help_text="str.format() template.")

    class Meta:
        """A Profile is attached to a Query at most once."""
        unique_together = [("query", "profile")]

    def __str__(self) -> str:
        """Returns "query -> profile"."""
        return f"{self.query} -> {self.profile}"


class CrawlRun(models.Model):
    """A single execution of a query, either scheduled or manually triggered."""

    class Trigger(models.TextChoices):
        """What started a Crawl Run: the schedule or a person."""
        SCHEDULED = "scheduled", "Scheduled"
        MANUAL = "manual", "Manual"

    class Status(models.TextChoices):
        """Where a Crawl Run is: pending, running, or finished as success, failed or cancelled."""
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    query = models.ForeignKey(Query, null=True, blank=True, on_delete=models.SET_NULL, related_name="runs")
    # Denormalized so history survives query deletion/renaming/reassignment, and so it stays
    # attributed to its owner even after that (SET_NULL, matching `query` above).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="crawl_runs"
    )
    query_name = models.CharField(max_length=255)
    spider_name = models.CharField(max_length=64)

    trigger = models.CharField(max_length=16, choices=Trigger.choices)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    # Set by the "Stop" action; polled cooperatively by the spider between pagination requests
    # (see Spider.run's `should_stop`), since a running crawl can't be force-killed safely.
    cancel_requested = models.BooleanField(default=False)

    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    items_found_count = models.PositiveIntegerField(default=0)
    new_items_count = models.PositiveIntegerField(default=0)
    # For crawl failures only: a crawl that finishes is `success` (or `cancelled`) whatever happened
    # to its Deliveries, which are recorded in the two fields below instead (see ADR-0002).
    error_message = models.TextField(blank=True)
    pending_deliveries_count = models.PositiveIntegerField(
        default=0, help_text="Pending Deliveries left for the Query after this run's delivery."
    )
    delivery_errors = models.TextField(
        blank=True, help_text="One line per Notification Profile that failed or was skipped."
    )

    class Meta:
        """Crawl Runs are listed newest first."""
        ordering = ["-started_at"]

    def __str__(self) -> str:
        """Returns the Query, Spider, start time and status of the run."""
        return f"{self.query_name} ({self.spider_name}) @ {self.started_at}: {self.status}"


class FoundItem(models.Model):
    """A single item scraped by a spider, deduplicated by content hash per spider/query."""

    run = models.ForeignKey(CrawlRun, null=True, blank=True, on_delete=models.SET_NULL, related_name="items")
    # Updated on every run that (re-)encounters this item, not just the run that first created
    # it -- lets the "Found" count on a run (which includes already-seen items, unlike "New")
    # link back to the actual items that made it up.
    last_seen_run = models.ForeignKey(CrawlRun, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    query = models.ForeignKey(Query, null=True, blank=True, on_delete=models.SET_NULL, related_name="items")
    # Denormalized so items survive query deletion/renaming/reassignment, and so they stay
    # attributed to their owner even after that (SET_NULL, matching `query` above).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="found_items"
    )
    query_name = models.CharField(max_length=255)
    spider_name = models.CharField(max_length=64)

    title = models.CharField(max_length=500, blank=True)
    url = models.URLField(max_length=2000, blank=True)
    price = models.CharField(max_length=64, blank=True)
    payload = models.JSONField(help_text="Full raw item dict as returned by the spider.")

    content_hash = models.CharField(max_length=64, db_index=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """An Item is unique per Spider, Query and content; Items are listed newest first."""
        unique_together = [("spider_name", "query_name", "content_hash")]
        ordering = ["-first_seen_at"]

    def __str__(self) -> str:
        """Returns the Item's title, else its URL, else its number."""
        return self.title or self.url or f"item #{self.pk}"


class Delivery(models.Model):
    """
    One Item sent to one Notification Profile attached to the Item's Query (see ADR-0002). It is
    *pending* until that Profile's Notificator accepts it, then *delivered*, or *expired* if it
    stays pending too long after the Item was found.
    """

    class Status(models.TextChoices):
        """Where a Delivery is: pending, delivered or expired."""
        PENDING = "pending", "Pending"
        DELIVERED = "delivered", "Delivered"
        EXPIRED = "expired", "Expired"

    item = models.ForeignKey(FoundItem, on_delete=models.CASCADE, related_name="deliveries")
    # The Profile rather than the QueryNotificationConfig attaching it: an attachment edited to
    # point at another Profile counts as detaching the old Profile and attaching the new one.
    profile = models.ForeignKey(NotificationProfile, on_delete=models.CASCADE, related_name="deliveries")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    # Set while a run is sending this pending Delivery, so an overlapping run of the Query leaves it
    # alone instead of sending it a second time.
    claim = models.UUIDField(null=True, blank=True, editable=False)
    claimed_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        """An Item is delivered to a Profile at most once."""
        unique_together = [("item", "profile")]

    def __str__(self) -> str:
        """Returns "item -> profile: status"."""
        return f"{self.item} -> {self.profile}: {self.status}"
