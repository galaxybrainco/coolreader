import pytest
from django.contrib.auth import get_user_model

from coolreader.oidc import CoolReaderOIDCBackend

pytestmark = pytest.mark.django_db


@pytest.fixture
def oidc_settings(settings):
    settings.OIDC_RP_CLIENT_ID = "coolreader"
    settings.OIDC_RP_CLIENT_SECRET = "secret"
    settings.OIDC_ADMIN_EMAILS = ["admin@example.com"]
    settings.OIDC_ADMIN_GROUPS = ["galaxybrain-admins"]
    return settings


@pytest.fixture
def backend(oidc_settings):
    return CoolReaderOIDCBackend()


def test_admin_redirects_anonymous_users_to_oidc(client, oidc_settings):
    response = client.get("/admin/")

    assert response.status_code == 302
    assert response.url.startswith("/oidc/authenticate/")
    assert "next=%2Fadmin%2F" in response.url


def test_admin_password_form_redirects_to_oidc(client, oidc_settings):
    response = client.get("/admin/login/")

    assert response.status_code == 302
    assert response.url.startswith("/oidc/authenticate/")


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
    assert response.url.startswith("/oidc/authenticate/")


def test_oidc_authenticate_redirects_to_pocket_id(client, oidc_settings):
    response = client.get("/oidc/authenticate/")

    assert response.status_code == 302
    assert response.url.startswith("https://auth.galaxybrain.co/authorize?")


def test_admin_falls_back_when_oidc_is_not_configured(client, settings):
    settings.OIDC_RP_CLIENT_ID = ""
    settings.OIDC_RP_CLIENT_SECRET = ""

    response = client.get("/admin/")

    assert response.status_code == 302
    assert "/admin/login/" in response.url


def test_backend_allows_configured_email(backend):
    assert backend.is_admin_claim({"email": "Admin@Example.com"})
    assert not backend.is_admin_claim({"email": "reader@example.com"})


def test_backend_allows_configured_group(backend):
    assert backend.is_admin_claim(
        {"email": "reader@example.com", "groups": ["galaxybrain-admins"]}
    )
    assert backend.is_admin_claim(
        {"email": "reader@example.com", "groups": "galaxybrain-admins other"}
    )
    assert not backend.is_admin_claim(
        {"email": "reader@example.com", "groups": ["other"]}
    )


def test_backend_creates_passwordless_superuser(backend):
    user = backend.create_user(
        {
            "email": "admin@example.com",
            "preferred_username": "phil",
            "sub": "abc",
        }
    )

    assert user is not None
    assert user.is_staff
    assert user.is_superuser
    assert not user.has_usable_password()


def test_backend_rejects_unknown_users(backend):
    user = backend.create_user(
        {"email": "reader@example.com", "preferred_username": "reader", "sub": "xyz"}
    )

    assert user is None
