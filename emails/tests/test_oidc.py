from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest
from django.conf import settings as django_settings
from django.contrib.auth import get_user_model
from social_core.backends.open_id_connect import OpenIdConnectAuth
from social_core.pipeline.social_auth import associate_by_email

from coolreader.oidc import grant_admin

pytestmark = pytest.mark.django_db

DISCOVERY = {
    "issuer": "https://auth.galaxybrain.co",
    "authorization_endpoint": "https://auth.galaxybrain.co/authorize",
    "token_endpoint": "https://auth.galaxybrain.co/token",
    "userinfo_endpoint": "https://auth.galaxybrain.co/userinfo",
    "jwks_uri": "https://auth.galaxybrain.co/jwks",
}


@pytest.fixture
def oidc_settings(settings):
    settings.SOCIAL_AUTH_OIDC_KEY = "coolreader"
    settings.SOCIAL_AUTH_OIDC_SECRET = "secret"
    settings.SOCIAL_AUTH_OIDC_OIDC_ENDPOINT = "https://auth.galaxybrain.co"
    settings.SOCIAL_AUTH_OIDC_AUTHORIZATION_URL = ""
    settings.SOCIAL_AUTH_OIDC_ACCESS_TOKEN_URL = ""
    settings.SOCIAL_AUTH_OIDC_USERINFO_URL = ""
    settings.SOCIAL_AUTH_OIDC_JWKS_URI = ""
    settings.OIDC_ADMIN_GROUPS = ["galaxybrain-admins"]
    return settings


@pytest.fixture
def oidc_discovery(monkeypatch):
    monkeypatch.setattr(OpenIdConnectAuth, "oidc_config", lambda self: DISCOVERY)
    return DISCOVERY


class FakeBackend:
    def __init__(self, groups):
        self.groups = groups

    def get_user_groups(self, response):
        return self.groups


@pytest.mark.parametrize("path", ["/login/oidc", "/login/oidc/"])
def test_oidc_begin_get_redirects_to_provider(
    client, oidc_settings, oidc_discovery, path
):
    response = client.get(path)

    assert response.status_code == 302
    parsed = urlparse(response.url)
    assert f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == (
        DISCOVERY["authorization_endpoint"]
    )
    query = parse_qs(parsed.query)
    assert query["client_id"] == ["coolreader"]
    assert query["response_type"] == ["code"]
    assert {"openid", "email", "profile", "groups"}.issubset(
        set(query["scope"][0].split())
    )
    assert query["code_challenge_method"] == ["S256"]
    assert query["code_challenge"][0]
    assert query["redirect_uri"][0].endswith("/complete/oidc")
    assert query["state"][0]
    assert query["nonce"][0]


@pytest.mark.parametrize("path", ["/login/oidc", "/login/oidc/"])
def test_oidc_begin_post_redirects_to_provider(
    client, oidc_settings, oidc_discovery, path
):
    response = client.post(path)

    assert response.status_code == 302
    parsed = urlparse(response.url)
    assert f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == (
        DISCOVERY["authorization_endpoint"]
    )
    query = parse_qs(parsed.query)
    assert query["redirect_uri"][0].endswith("/complete/oidc")


def test_admin_login_redirects_to_oidc(client, oidc_settings):
    response = client.get("/admin/login/")

    assert response.status_code == 302
    assert response.url == "/login/oidc?next=%2Fadmin%2F"


def test_admin_login_preserves_safe_next(client, oidc_settings):
    response = client.get("/admin/login/?next=/admin/emails/")

    assert response.status_code == 302
    query = parse_qs(urlparse(response.url).query)
    assert query["next"] == ["/admin/emails/"]


def test_admin_login_rejects_unsafe_next(client, oidc_settings):
    response = client.get("/admin/login/?next=https://evil.example/")

    assert response.status_code == 302
    query = parse_qs(urlparse(response.url).query)
    assert query["next"] == ["/admin/"]


def test_admin_login_falls_back_when_oidc_is_not_configured(client, settings):
    settings.SOCIAL_AUTH_OIDC_KEY = ""
    settings.SOCIAL_AUTH_OIDC_SECRET = ""

    response = client.get("/admin/login/")

    assert response.status_code == 200


def test_pipeline_associates_by_email_and_grants_admin():
    pipeline = list(django_settings.SOCIAL_AUTH_PIPELINE)

    assert "social_core.pipeline.social_auth.associate_by_email" in pipeline
    assert "coolreader.oidc.grant_admin" in pipeline
    assert pipeline.index("social_core.pipeline.social_auth.associate_by_email") > (
        pipeline.index("social_core.pipeline.social_auth.social_user")
    )
    assert pipeline.index("coolreader.oidc.grant_admin") > pipeline.index(
        "social_core.pipeline.user.create_user"
    )


def test_grant_admin_promotes_existing_user_in_admins_group(oidc_settings):
    user = get_user_model().objects.create_user(username="admin", password="pw")

    grant_admin(backend=FakeBackend(["galaxybrain-admins"]), response={}, user=user)

    user.refresh_from_db()
    assert user.is_staff
    assert user.is_superuser


def test_grant_admin_leaves_non_admin_user_unchanged(oidc_settings):
    user = get_user_model().objects.create_user(username="reader", password="pw")

    grant_admin(backend=FakeBackend(["other"]), response={}, user=user)

    user.refresh_from_db()
    assert not user.is_staff
    assert not user.is_superuser


def test_grant_admin_promotes_fresh_user_in_admins_group(oidc_settings):
    user = get_user_model().objects.create_user(username="fresh", password="pw")

    grant_admin(backend=FakeBackend(["galaxybrain-admins"]), response={}, user=user)

    user.refresh_from_db()
    assert user.is_staff
    assert user.is_superuser


def test_grant_admin_uses_configured_admin_groups(oidc_settings):
    oidc_settings.OIDC_ADMIN_GROUPS = ["staff"]
    user = get_user_model().objects.create_user(username="staffer", password="pw")

    grant_admin(backend=FakeBackend(["staff"]), response={}, user=user)

    user.refresh_from_db()
    assert user.is_staff
    assert user.is_superuser


def test_associate_by_email_links_existing_user():
    existing = get_user_model().objects.create_user(
        username="existing", email="person@example.com", password="pw"
    )

    class FakeStrategy:
        storage = SimpleNamespace(
            user=SimpleNamespace(get_users_by_email=lambda email: [existing])
        )

    backend = SimpleNamespace(strategy=FakeStrategy())

    result = associate_by_email(backend, {"email": "person@example.com"})

    assert result == {"user": existing, "is_new": False}
