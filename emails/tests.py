from django.test import TestCase

from .models import Email


class EmailModelTests(TestCase):
    def test_email_create(self):
        email = Email.objects.create(subject="Hello world")

        fetch_email = Email.objects.get(uuid=email.uuid)
        self.assertEqual(email.subject, fetch_email.subject)
