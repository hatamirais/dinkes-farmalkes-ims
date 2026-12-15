from django.core.management.base import BaseCommand, CommandError

from apps.stock.import_previews import PREVIEW_TTL_SECONDS, cleanup_stale_files


class Command(BaseCommand):
    help = (
        "Delete stale opening-balance CSV preview files from the private "
        "import_previews directory."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--max-age-minutes",
            type=int,
            default=PREVIEW_TTL_SECONDS // 60,
            help="Delete preview files older than this many minutes (default: %(default)s).",
        )

    def handle(self, *args, **options):
        max_age_minutes = options["max_age_minutes"]
        if max_age_minutes < 1:
            raise CommandError("--max-age-minutes must be at least 1.")
        count = cleanup_stale_files(max_age_seconds=max_age_minutes * 60)
        self.stdout.write(f"Deleted {count} stale opening balance import preview files.")
