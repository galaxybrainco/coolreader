import mimetypes
from pathlib import Path
from urllib.parse import quote

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Upload collected static files (STATIC_ROOT) to Bunny Storage."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run", action="store_true", help="List files without uploading"
        )

    def handle(self, *args, **options):
        zone = settings.BUNNY_STORAGE_ZONE
        access_key = settings.BUNNY_STORAGE_API_KEY
        host = settings.BUNNY_STORAGE_HOST

        if not zone or not access_key:
            self.stdout.write(
                self.style.WARNING(
                    "Bunny Storage is not configured; skipping static sync"
                )
            )
            return

        static_root = Path(settings.STATIC_ROOT)
        if not static_root.exists():
            raise CommandError(
                f"{static_root} does not exist. Run collectstatic first."
            )

        base_url = f"https://{host}/{zone}"
        headers = {"AccessKey": access_key}
        uploaded = 0

        for path in sorted(static_root.rglob("*")):
            if not path.is_file():
                continue
            relative_path = path.relative_to(static_root).as_posix()
            url = f"{base_url}/{quote(relative_path)}"

            if options["dry_run"]:
                self.stdout.write(f"would upload {relative_path}")
                continue

            content_type = (
                mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            )
            with path.open("rb") as file_handle:
                response = requests.put(
                    url,
                    data=file_handle,
                    headers={**headers, "Content-Type": content_type},
                    timeout=60,
                )
            if response.status_code not in (200, 201, 204):
                raise CommandError(
                    f"Upload failed for {relative_path}: "
                    f"{response.status_code} {response.text[:200]}"
                )
            uploaded += 1

        self.stdout.write(
            self.style.SUCCESS(f"Uploaded {uploaded} files to Bunny Storage")
        )
