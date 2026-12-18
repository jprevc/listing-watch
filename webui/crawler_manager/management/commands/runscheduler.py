"""The `runscheduler` management command: runs the durable scheduler as its own process."""

from crawler_manager import scheduling
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Runs the durable, cron-driven scheduler that triggers active Queries."""
    help = "Runs the durable, cron-driven scheduler that periodically triggers active queries."

    def add_arguments(self, parser):
        """Adds the `--sync-interval` option."""
        parser.add_argument(
            "--sync-interval",
            type=int,
            default=60,
            help="Seconds between reconciling scheduled jobs with the current set of active queries (default: 60).",
        )

    def handle(self, *args, **options):
        """Runs the scheduler until the process is stopped."""
        self.stdout.write(self.style.SUCCESS("Starting scheduler..."))
        scheduling.run_scheduler_forever(sync_interval_seconds=options["sync_interval"])
