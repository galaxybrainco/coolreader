import base64
import json

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from emails.models import EmailAddress, EmailMessage
from emails.views import store_postmark_email

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user(username="demo", password="pw")


@pytest.fixture
def address(user):
    return EmailAddress.objects.create(code="demo", user=user)


def sample_payload(**overrides):
    payload = {
        "MessageID": "postmark-123",
        "From": "sender@example.com",
        "To": "demo@coolreader.local",
        "OriginalRecipient": "demo@coolreader.local",
        "ToFull": [{"Email": "demo@coolreader.local", "Name": ""}],
        "Subject": "Hello there",
        "TextBody": "Plain body",
        "HtmlBody": "<p>HTML body</p>",
    }
    payload.update(overrides)
    return payload


def basic_auth(username="user", password="pass"):
    token = base64.b64encode(f"{username}:{password}".encode()).decode()
    return f"Basic {token}"


def test_store_postmark_email_links_user_and_address(address, user):
    email = store_postmark_email(sample_payload())

    assert email.receiving_address == address
    assert email.receiving_user == user
    assert email.sender == "sender@example.com"
    assert email.subject == "Hello there"
    assert email.text_content == "Plain body"
    assert email.html_content == "<p>HTML body</p>"


def test_store_postmark_email_handles_plus_addressing(address):
    payload = sample_payload(OriginalRecipient="demo+news@coolreader.local")
    payload["ToFull"] = []

    email = store_postmark_email(payload)

    assert email.receiving_address == address


def test_store_postmark_email_handles_display_name_recipient(address):
    payload = sample_payload(OriginalRecipient="Cool Reader <demo@coolreader.local>")
    payload["ToFull"] = []

    email = store_postmark_email(payload)

    assert email.receiving_address == address
    assert email.recipient == "demo@coolreader.local"


def test_webhook_requires_basic_auth(client, settings):
    settings.POSTMARK_WEBHOOK_USERNAME = "user"
    settings.POSTMARK_WEBHOOK_PASSWORD = "pass"
    settings.DEBUG = False

    response = client.post(
        reverse("email-incoming"),
        data=json.dumps(sample_payload()),
        content_type="application/json",
    )

    assert response.status_code == 401
    assert EmailMessage.objects.count() == 0


def test_webhook_stores_message(client, settings, address):
    settings.POSTMARK_WEBHOOK_USERNAME = "user"
    settings.POSTMARK_WEBHOOK_PASSWORD = "pass"

    response = client.post(
        reverse("email-incoming"),
        data=json.dumps(sample_payload()),
        content_type="application/json",
        HTTP_AUTHORIZATION=basic_auth(),
    )

    assert response.status_code == 200
    assert EmailMessage.objects.count() == 1
    assert EmailMessage.objects.get().receiving_address == address


def test_webhook_deduplicates_by_message_id(client, settings):
    settings.POSTMARK_WEBHOOK_USERNAME = "user"
    settings.POSTMARK_WEBHOOK_PASSWORD = "pass"

    client.post(
        reverse("email-incoming"),
        data=json.dumps(sample_payload()),
        content_type="application/json",
        HTTP_AUTHORIZATION=basic_auth(),
    )
    client.post(
        reverse("email-incoming"),
        data=json.dumps(sample_payload(Subject="Updated subject")),
        content_type="application/json",
        HTTP_AUTHORIZATION=basic_auth(),
    )

    assert EmailMessage.objects.count() == 1
    assert EmailMessage.objects.get().subject == "Updated subject"


def test_webhook_rejects_bad_json(client, settings):
    settings.POSTMARK_WEBHOOK_USERNAME = "user"
    settings.POSTMARK_WEBHOOK_PASSWORD = "pass"

    response = client.post(
        reverse("email-incoming"),
        data="not json",
        content_type="application/json",
        HTTP_AUTHORIZATION=basic_auth(),
    )

    assert response.status_code == 400
    assert EmailMessage.objects.count() == 0


def test_webhook_rejects_payload_without_message_id(client, settings):
    settings.POSTMARK_WEBHOOK_USERNAME = "user"
    settings.POSTMARK_WEBHOOK_PASSWORD = "pass"
    payload = sample_payload()
    payload.pop("MessageID")

    response = client.post(
        reverse("email-incoming"),
        data=json.dumps(payload),
        content_type="application/json",
        HTTP_AUTHORIZATION=basic_auth(),
    )

    assert response.status_code == 400
    assert EmailMessage.objects.count() == 0
