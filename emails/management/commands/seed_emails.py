from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from emails.models import EmailAddress, EmailMessage

SAMPLE_EMAILS = [
    {
        "message_id": "seed-welcome@coolreader.local",
        "sender": "hello@coolreader.app",
        "subject": "Welcome to Cool Reader",
        "text_content": "This is your inbox. Search, read, and enjoy.",
        "html_content": (
            "<h1>Welcome to Cool Reader</h1>"
            "<p>This is your inbox. <strong>Search</strong>, read, and enjoy.</p>"
        ),
    },
    {
        "message_id": "seed-newsletter@coolreader.local",
        "sender": "news@example.com",
        "subject": "Weekly reading list",
        "text_content": "Three good long reads for the weekend.",
        "html_content": (
            "<h2>Three good long reads</h2>"
            "<ul><li>The first one</li><li>The second one</li><li>The third one</li></ul>"
        ),
    },
    {
        "message_id": "seed-hostile@coolreader.local",
        "sender": "attacker@example.com",
        "subject": "Definitely safe HTML",
        "text_content": "This message tries to run a script.",
        "html_content": (
            "<p>This should render without running anything.</p>"
            "<script>alert('xss')</script>"
            "<img src=x onerror=\"alert('xss')\">"
            "<a href=\"javascript:alert('xss')\">click</a>"
        ),
    },
]


class Command(BaseCommand):
    help = "Create a demo user, address, and sample inbox for local development."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo")
        parser.add_argument("--code", default="demo")

    def handle(self, *args, **options):
        User = get_user_model()
        user, created = User.objects.get_or_create(
            username=options["username"],
            defaults={"email": f"{options['username']}@example.com"},
        )
        if created:
            user.set_unusable_password()
            user.save()

        address, _ = EmailAddress.objects.get_or_create(
            code=options["code"], defaults={"user": user}
        )
        if address.user_id != user.id:
            address.user = user
            address.save()

        for sample in SAMPLE_EMAILS:
            email, created = EmailMessage.objects.get_or_create(
                message_id=sample["message_id"],
                defaults={
                    "sender": sample["sender"],
                    "recipient": f"{address.code}@coolreader.local",
                    "subject": sample["subject"],
                    "text_content": sample["text_content"],
                    "html_content": sample["html_content"],
                    "receiving_address": address,
                    "receiving_user": user,
                },
            )
            if not created:
                email.receiving_address = address
                email.receiving_user = user
                email.save(update_fields=["receiving_address", "receiving_user"])

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(SAMPLE_EMAILS)} emails for {user.username} "
                f"(address code: {address.code})"
            )
        )
