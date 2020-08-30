from rest_framework import serializers

from .models import EmailMessage
from django.contrib.auth.models import User
from django.conf import settings


class EmailMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailMessage
        fields = (
            "uuid",
            "created",
            "updated",
            "sender",
            "recipient",
            "subject",
            "message_id",
            "text_content",
            "html_content",
        )
