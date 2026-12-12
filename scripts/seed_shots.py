"""
Adds a little history on top of `demo/seed_demo.py`, so the Items and Runs pages have rows to show.
Synthetic data only. Run through `manage.py shell` after the demo seed.
"""

from __future__ import annotations

from crawler_manager.models import CrawlRun, FoundItem, Query
from django.contrib.auth import get_user_model
from django.utils import timezone

user = get_user_model().objects.get(username="demo")
for query in Query.objects.filter(user=user):
    if CrawlRun.objects.filter(query=query).exists():
        continue
    run = CrawlRun.objects.create(
        query=query,
        user=user,
        query_name=query.name,
        spider_name=query.spider_name,
        trigger=CrawlRun.Trigger.SCHEDULED,
        status=CrawlRun.Status.SUCCESS,
        started_at=timezone.now(),
        finished_at=timezone.now(),
        items_found_count=3,
        new_items_count=3,
    )
    for number, price in enumerate(("€45", "€80", "€120"), start=1):
        FoundItem.objects.create(
            run=run,
            last_seen_run=run,
            query=query,
            user=user,
            query_name=query.name,
            spider_name=query.spider_name,
            title=f"Demo listing {number}",
            url=f"http://market.demo.test:8001/item/{number}",
            price=price,
            payload={"title": f"Demo listing {number}", "price": price},
            content_hash=f"demo-{query.pk}-{number}",
        )
