"""The Django admin for the Crawler Manager's models."""

from django.contrib import admin

from crawler_manager.models import CrawlRun, Delivery, FoundItem, NotificationProfile, Query, QueryNotificationConfig


class QueryNotificationConfigInline(admin.TabularInline):
    """Edits a Query's attached Notification Profiles inline on the Query's admin page."""
    model = QueryNotificationConfig
    extra = 1


@admin.register(Query)
class QueryAdmin(admin.ModelAdmin):
    """Admin for Queries, with their attached Notification Profiles inline."""
    list_display = ("name", "user", "spider_name", "url", "schedule_mode", "cron_schedule", "is_active", "updated_at")
    list_filter = ("user", "spider_name", "is_active")
    search_fields = ("name", "url")
    inlines = [QueryNotificationConfigInline]


@admin.register(NotificationProfile)
class NotificationProfileAdmin(admin.ModelAdmin):
    """Admin for Notification Profiles."""
    list_display = ("name", "user", "notificator_name", "is_default", "updated_at")
    list_filter = ("user", "notificator_name", "is_default")
    search_fields = ("name",)


@admin.register(FoundItem)
class FoundItemAdmin(admin.ModelAdmin):
    """Admin for Found Items, browsable by first-seen date."""
    list_display = ("spider_name", "query_name", "user", "title", "price", "first_seen_at")
    list_filter = ("spider_name", "query_name", "user")
    search_fields = ("title", "url")
    date_hierarchy = "first_seen_at"


@admin.register(CrawlRun)
class CrawlRunAdmin(admin.ModelAdmin):
    """Admin for Crawl Runs, browsable by start date."""
    list_display = (
        "query_name",
        "user",
        "spider_name",
        "trigger",
        "status",
        "started_at",
        "finished_at",
        "items_found_count",
        "new_items_count",
        "pending_deliveries_count",
    )
    list_filter = ("status", "trigger", "spider_name", "user")
    search_fields = ("query_name", "error_message", "delivery_errors")
    date_hierarchy = "started_at"


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    """Admin for Deliveries of Items to Notification Profiles."""
    list_display = ("item", "profile", "status", "created_at", "delivered_at")
    list_filter = ("status", "profile")
    list_select_related = ("item", "profile")
    raw_id_fields = ("item",)
    date_hierarchy = "created_at"
