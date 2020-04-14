import uuid

from django.db import models


class Email(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    sender = models.CharField(max_length=255, blank=True)
    subject = models.CharField(max_length=255, blank=True)
    message_id = models.CharField(max_length=100, blank=True)
    text_content = models.TextField(blank=True)
    html_content = models.TextField(blank=True)
