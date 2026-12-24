import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from emails.models import EmailAddress, EmailMessage

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user(username="demo", password="pw")


@pytest.fixture
def other_user():
    return get_user_model().objects.create_user(username="other", password="pw")


@pytest.fixture
def address(user):
    return EmailAddress.objects.create(code="demo", user=user)


def make_email(address, subject="Hello", **kwargs):
    defaults = {
        "sender": "sender@example.com",
        "recipient": f"{address.code}@coolreader.local",
        "subject": subject,
        "text_content": "Body text",
        "html_content": "<p>Body text</p>",
        "receiving_address": address,
        "receiving_user": address.user,
    }
    defaults.update(kwargs)
    return EmailMessage.objects.create(**defaults)


def test_inbox_requires_login(client):
    response = client.get(reverse("home"))
    assert response.status_code == 302
    assert reverse("login") in response.url


def test_login_page_renders(client):
    response = client.get(reverse("login"))
    assert response.status_code == 200
    assert b"Log in" in response.content


def test_inbox_only_shows_own_mail(client, user, address, other_user):
    other_address = EmailAddress.objects.create(code="other", user=other_user)
    mine = make_email(address, subject="Mine")
    make_email(other_address, subject="Theirs")

    client.force_login(user)
    response = client.get(reverse("home"))

    assert response.status_code == 200
    assert [email.uuid for email in response.context["emails"]] == [mine.uuid]


def test_search_filters_messages(client, user, address):
    make_email(address, subject="Invoice for March")
    make_email(address, subject="Weekend plans")

    client.force_login(user)
    response = client.get(reverse("home"), {"q": "invoice"})

    assert len(response.context["emails"]) == 1
    assert response.context["emails"][0].subject == "Invoice for March"


def test_detail_marks_message_read(client, user, address):
    email = make_email(address)
    assert email.is_read is False

    client.force_login(user)
    response = client.get(reverse("email-detail", args=[email.uuid]))

    assert response.status_code == 200
    email.refresh_from_db()
    assert email.is_read is True


def test_detail_htmx_returns_partial(client, user, address):
    email = make_email(address)

    client.force_login(user)
    response = client.get(
        reverse("email-detail", args=[email.uuid]), HTTP_HX_REQUEST="true"
    )

    assert response.status_code == 200
    assert b"<html" not in response.content
    assert b"email-detail" in response.content


def test_read_toggle_flips_state(client, user, address):
    email = make_email(address)

    client.force_login(user)
    response = client.post(reverse("email-read-toggle", args=[email.uuid]))

    assert response.status_code == 200
    email.refresh_from_db()
    assert email.is_read is True
    assert b"Mark unread" in response.content


def test_email_html_is_sanitized(client, user, address):
    email = make_email(
        address,
        html_content=(
            "<p>Hello</p><script>alert(1)</script>"
            "<img src=x onerror=\"alert(1)\">"
            "<a href=\"javascript:alert(1)\">link</a>"
        ),
    )

    client.force_login(user)
    response = client.get(reverse("email-html", args=[email.uuid]))

    body = response.content.decode()
    assert response.status_code == 200
    assert "<script" not in body
    assert "onerror" not in body
    assert "javascript:" not in body
    assert "<p>Hello</p>" in body
    assert "<style>" in body
    assert "max-width: 100%" in body
    assert "sandbox" in response["Content-Security-Policy"]
    assert response["X-Frame-Options"] == "SAMEORIGIN"


def test_other_users_message_is_not_accessible(client, user, other_user):
    other_address = EmailAddress.objects.create(code="other", user=other_user)
    email = make_email(other_address)

    client.force_login(user)
    response = client.get(reverse("email-detail", args=[email.uuid]))

    assert response.status_code == 404
