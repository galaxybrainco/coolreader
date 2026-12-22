import dj_database_url
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

from coolreader.settings import *  # noqa: F401,F403
from coolreader.settings import env


def required_env(name):
    value = env(name)
    if not value:
        raise RuntimeError(f"Set the {name} environment variable")
    return value


DEBUG = False
SECRET_KEY = required_env("SECRET_KEY")
ALLOWED_HOSTS = [
    host.strip()
    for host in env("ALLOWED_HOSTS", ".coolreader.app").split(",")
    if host.strip()
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

DATABASES["default"] = dj_database_url.parse(required_env("DATABASE_URL"))  # noqa: F405

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

if SENTRY_DSN := env("SENTRY_DSN"):  # noqa: F405
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration()],
        send_default_pii=True,
    )
