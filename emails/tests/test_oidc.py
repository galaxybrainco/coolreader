from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from social_core.exceptions import AuthPolicyError

from coolreader.social import grant_admin, is_admin, require_admin

pytestmark = pytest.mark.django_db


@pytest.fixture
def oidc_settings(settings):
    settings.SOCIAL_AUTH_OIDC_KEY = "coolreader"
    settings.SOCIAL_AUTH_OIDC_SECRET = "secret"
    settings.SOCIAL_AUTH_ADMIN_EMAILS = ["admin@example.com"]
    settings.SOCIAL_AUTH_ADMIN_GROUPS = ["galaxybrain-admins"]
    return settings


def test_admin_redirects_anonymous_users_to_oidc(client, oidc_settings):
    response = client.get("/admin/")

    assert response.status_code == 302
    assert response.url.startswith("/social/login/oidc/")
    assert "next=%2Fadmin%2F" in response.url


def test_admin_password_form_redirects_to_oidc(client, oidc_settings):
    response = client.get("/admin/login/")

    assert response.status_code == 302
    assert response.url.startswith("/social/login/oidc/")


def test_admin_allows_staff_users(client, oidc_settings):
    user = get_user_model().objects.create_user(
        username="admin", password="pw", is_staff=True
    )
    client.force_login(user)

    response = client.get("/admin/")

    assert response.status_code == 200


def test_admin_rejects_non_staff_users(client, oidc_settings):
    user = get_user_model().objects.create_user(username="reader", password="pw")
    client.force_login(user)

    response = client.get("/admin/")

    assert response.status_code == 302
    assert response.url.startswith("/social/login/oidc/")


def test_admin_falls_back_when_oidc_is_not_configured(client, settings):
    settings.SOCIAL_AUTH_OIDC_KEY = ""
    settings.SOCIAL_AUTH_OIDC_SECRET = ""

    response = client.get("/admin/")

    assert response.status_code == 302
    assert "/admin/login/" in response.url


def test_is_admin_allows_configured_email(oidc_settings):
    oidc_settings.SOCIAL_AUTH_ADMIN_EMAILS = ["Admin@Example.com"]

    assert is_admin({"email": "admin@example.com"})
    assert not is_admin({"email": "reader@example.com"})


def test_is_admin_allows_configured_group(oidc_settings):
    assert is_admin(
        {"email": "reader@example.com", "groups": ["galaxybrain-admins"]}
    )
    assert is_admin(
        {"email": "reader@example.com", "groups": "galaxybrain-admins other"}
    )
    assert not is_admin({"email": "reader@example.com", "groups": ["other"]})


def test_require_admin_rejects_unknown_users(oidc_settings):
    oidc_settings.SOCIAL_AUTH_ADMIN_EMAILS = []
    oidc_settings.SOCIAL_AUTH_ADMIN_GROUPS = []

    with pytest.raises(AuthPolicyError):
        require_admin(
            backend=SimpleNamespace(name="oidc"),
            details={"email": "reader@example.com"},
            response={"email": "reader@example.com"},
        )


def test_grant_admin_promotes_and_removes_password(oidc_settings):
    user = get_user_model().objects.create_user(username="admin", password="pw")

    grant_admin(backend=SimpleNamespace(name="oidc"), user=user)

    user.refresh_from_db()
    assert user.is_staff
    assert user.is_superuser
    assert not user.has_usable_password()
