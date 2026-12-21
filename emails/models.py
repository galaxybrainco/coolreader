import uuid

from django.db import models
from django.conf import settings


class EmailAddress(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    code = models.CharField(max_length=100, blank=True, unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=models.CASCADE
    )

    def get_code(self):
        if hasattr(self, "_code"):
            if not self.code:
                self.code = str(self.uuid)[:8]
                self.save()
            self._code = self.code
        return self._code


class EmailMessage(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    sender = models.EmailField(max_length=254, blank=True)
    recipient = models.EmailField(max_length=254, blank=True)
    subject = models.CharField(max_length=254, blank=True)
    message_id = models.CharField(max_length=100, blank=True)
    text_content = models.TextField(blank=True)
    html_content = models.TextField(blank=True)
    is_read = models.BooleanField(default=False)
    receiving_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=models.CASCADE
    )
    receiving_address = models.ForeignKey(
        EmailAddress, blank=True, null=True, on_delete=models.CASCADE
    )


class IncomingWebhook(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    confirmation_url = models.URLField(blank=True)
    topic_arn = models.CharField(blank=True, max_length=255)

    class Meta:
        db_table = "incoming_webhooks"

