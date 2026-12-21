from email import message_from_string
from email.policy import SMTPUTF8
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from emails.models import EmailAddress, EmailMessage


class Command(BaseCommand):
    help = "Import one or more .eml files into an address's inbox."

    def add_arguments(self, parser):
        parser.add_argument("paths", nargs="+", type=Path)
        parser.add_argument("--code", required=True, help="Recipient address code")
        parser.add_argument("--username", default="demo")

    def handle(self, *args, **options):
        User = get_user_model()
        try:
            user = User.objects.get(username=options["username"])
        except User.DoesNotExist as exc:
            raise CommandError(f"No user named {options['username']}") from exc

        address, _ = EmailAddress.objects.get_or_create(
            code=options["code"], defaults={"user": user}
        )

        imported = 0
        for path in options["paths"]:
            content = path.read_text(errors="replace")
            parsed = message_from_string(content, policy=SMTPUTF8)
            text_body = parsed.get_body(preferencelist=("plain",))
            html_body = parsed.get_body(preferencelist=("html", "plain"))
            EmailMessage.objects.create(
                sender=parsed.get("From", ""),
                recipient=parsed.get("To", "") or address.code,
                subject=parsed.get("Subject", ""),
                message_id=parsed.get("Message-ID", f"import-{path.name}"),
                text_content=text_body.get_content() if text_body else "",
                html_content=html_body.get_content() if html_body else "",
                receiving_address=address,
                receiving_user=user,
            )
            imported += 1

        self.stdout.write(
            self.style.SUCCESS(f"Imported {imported} message(s) into {address.code}")
        )
