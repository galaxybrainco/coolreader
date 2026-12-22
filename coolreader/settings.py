import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env(name, default=None):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


SECRET_KEY = env("SECRET_KEY", "dev-insecure-coolreader-secret-key")
DEBUG = env_bool("DEBUG", True)

ALLOWED_HOSTS = [
    host.strip()
    for host in env(
        "ALLOWED_HOSTS", ".localhost,localhost,127.0.0.1,.ngrok.io"
    ).split(",")
    if host.strip()
]

# Postmark inbound webhook. When both are empty, only DEBUG mode allows requests.
POSTMARK_WEBHOOK_USERNAME = env("POSTMARK_WEBHOOK_USERNAME", "")
POSTMARK_WEBHOOK_PASSWORD = env("POSTMARK_WEBHOOK_PASSWORD", "")

# Bunny Storage/CDN for collected static assets
BUNNY_STORAGE_ZONE = env("BUNNY_STORAGE_ZONE", "")
BUNNY_STORAGE_API_KEY = env("BUNNY_STORAGE_API_KEY", "")
BUNNY_STORAGE_HOST = env("BUNNY_STORAGE_HOST", "storage.bunnycdn.com")
BUNNY_CDN_HOSTNAME = env("BUNNY_CDN_HOSTNAME", "").strip()

# Twilio (used by stagedoor for SMS login)
TWILIO_ACCOUNT_SID = env("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = env("TWILIO_AUTH_TOKEN", "")
TWILIO_NUMBER = env("TWILIO_NUMBER", "")

# Email
EMAIL_BACKEND = env(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend"
    if DEBUG
    else "django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = env("EMAIL_HOST", "smtp.mailgun.org")
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "Cool Reader <hello@coolreader.app>")

# stagedoor
STAGEDOOR_LOGIN_REDIRECT = "/"
STAGEDOOR_DEFAULT_FROM_EMAIL = DEFAULT_FROM_EMAIL
STAGEDOOR_SUPPORT_EMAIL = env("STAGEDOOR_SUPPORT_EMAIL", "hello@galaxybrain.co")
STAGEDOOR_SITE_NAME = "Cool Reader"
STAGEDOOR_ENABLE_EMAIL_OVERRIDE = env_bool("STAGEDOOR_ENABLE_EMAIL_OVERRIDE", True)

# Pocket ID OIDC for Django admin
OIDC_RP_CLIENT_ID = env("OIDC_CLIENT_ID", "")
OIDC_RP_CLIENT_SECRET = env("OIDC_CLIENT_SECRET", "")
OIDC_RP_SCOPES = "openid email profile groups"
OIDC_RP_SIGN_ALGO = "RS256"
OIDC_OP_AUTHORIZATION_ENDPOINT = env(
    "OIDC_AUTHORIZATION_ENDPOINT", "https://auth.galaxybrain.co/authorize"
)
OIDC_OP_TOKEN_ENDPOINT = env(
    "OIDC_TOKEN_ENDPOINT", "https://auth.galaxybrain.co/api/oidc/token"
)
OIDC_OP_USER_ENDPOINT = env(
    "OIDC_USERINFO_ENDPOINT", "https://auth.galaxybrain.co/api/oidc/userinfo"
)
OIDC_OP_JWKS_ENDPOINT = env(
    "OIDC_JWKS_ENDPOINT", "https://auth.galaxybrain.co/.well-known/jwks.json"
)
OIDC_CREATE_USER = True
OIDC_STORE_ACCESS_TOKEN = False
OIDC_STORE_ID_TOKEN = False
OIDC_ADMIN_EMAILS = [
    email.strip().lower()
    for email in env("OIDC_ADMIN_EMAILS", "").split(",")
    if email.strip()
]
OIDC_ADMIN_GROUPS = [
    group.strip() for group in env("OIDC_ADMIN_GROUPS", "").split(",") if group.strip()
]

LOGIN_URL = "/login"
LOGIN_REDIRECT_URL = "/"
LOGIN_REDIRECT_URL_FAILURE = "/login"
LOGOUT_REDIRECT_URL = "/"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "whitenoise.runserver_nostatic",
    "mozilla_django_oidc",
    "stagedoor",
    "emails",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "coolreader.middleware.AdminOIDCMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

AUTHENTICATION_BACKENDS = (
    "coolreader.oidc.CoolReaderOIDCBackend",
    "stagedoor.backends.EmailTokenBackend",
    "stagedoor.backends.SMSTokenBackend",
)

ROOT_URLCONF = "coolreader.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "coolreader.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

STATIC_URL = (
    f"https://{BUNNY_CDN_HOSTNAME}/" if BUNNY_CDN_HOSTNAME else "/static/"
)
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"] if (BASE_DIR / "static").exists() else []

DATA_UPLOAD_MAX_MEMORY_SIZE = int(
    env("DATA_UPLOAD_MAX_MEMORY_SIZE", str(25 * 1024 * 1024))
)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": (
                "%(asctime)s [%(process)d] [%(levelname)s] "
                "filename=%(filename)s lineno=%(lineno)s %(message)s"
            ),
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
        "simple": {"format": "%(levelname)s %(message)s"},
    },
    "handlers": {
        "null": {"level": "DEBUG", "class": "logging.NullHandler"},
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "loggers": {
        "django": {"handlers": ["console"], "propagate": True},
        "django.request": {"handlers": ["console"], "level": "ERROR"},
    },
}
