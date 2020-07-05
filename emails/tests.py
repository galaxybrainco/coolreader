from django.test import TestCase

from .models import EmailMessage


class EmailModelTests(TestCase):
    def test_email_create(self):
        email = EmailMessage.objects.create(subject="Hello world")

        fetch_email = EmailMessage.objects.get(uuid=email.uuid)
        self.assertEqual(email.subject, fetch_email.subject)
