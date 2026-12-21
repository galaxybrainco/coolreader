import json
from email.message import EmailMessage as MIMEMessage

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from emails.models import EmailAddress, EmailMessage, IncomingWebhook
from emails.views import store_email

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user(username="demo", password="pw")


@pytest.fixture
def address(user):
    return EmailAddress.objects.create(code="demo", user=user)


def sample_message():
    return {
        "mail": {
            "messageId": "abc123",
            "source": "sender@example.com",
            "destination": ["demo@coolreader.local"],
            "commonHeaders": {"subject": "Hello there"},
        }
    }


def sample_mime():
    message = MIMEMessage()
    message["From"] = "sender@example.com"
    message["To"] = "demo@coolreader.local"
    message["Subject"] = "Hello there"
    message.set_content("Plain body")
    message.add_alternative("<p>HTML body</p>", subtype="html")
    return message.as_string()


def test_store_email_links_user_and_address(address, user):
    email = store_email(sample_mime(), sample_message())

    assert email.receiving_address == address
    assert email.receiving_user == user
    assert email.subject == "Hello there"
    assert "Plain body" in email.text_content
    assert "<p>HTML body</p>" in email.html_content


def test_webhook_requires_secret(client, settings):
    settings.SNS_WEBHOOK_SECRET = "secret"
    settings.DEBUG = False

    response = client.post(
        reverse("email-incoming"),
        data=json.dumps({"Type": "Notification"}),
        content_type="application/json",
    )

    assert response.status_code == 403


def test_webhook_records_subscription_confirmation(client, settings):
    settings.SNS_WEBHOOK_SECRET = "secret"

    response = client.post(
        reverse("email-incoming"),
        data=json.dumps(
            {
                "Type": "SubscriptionConfirmation",
                "SubscribeURL": "https://example.com/confirm",
                "TopicArn": "arn:aws:sns:example",
            }
        ),
        content_type="application/json",
        HTTP_X_WEBHOOK_SECRET="secret",
    )

    assert response.status_code == 200
    assert IncomingWebhook.objects.count() == 1


def test_webhook_dispatches_notifications(client, settings, monkeypatch):
    settings.SNS_WEBHOOK_SECRET = "secret"
    calls = []
    monkeypatch.setattr(
        "emails.views.process_notification", lambda message: calls.append(message)
    )

    response = client.post(
        reverse("email-incoming"),
        data=json.dumps({"Type": "Notification", "Message": json.dumps({"a": 1})}),
        content_type="application/json",
        HTTP_X_WEBHOOK_SECRET="secret",
    )

    assert response.status_code == 200
    assert calls == [{"a": 1}]


def test_webhook_rejects_bad_json(client, settings):
    settings.SNS_WEBHOOK_SECRET = "secret"

    response = client.post(
        reverse("email-incoming"),
        data="not json",
        content_type="application/json",
        HTTP_X_WEBHOOK_SECRET="secret",
    )

    assert response.status_code == 400
    assert EmailMessage.objects.count() == 0
