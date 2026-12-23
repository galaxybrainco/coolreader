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

# --- Staff OIDC login (social-app-django / Pocket ID) ---
SOCIAL_AUTH_OIDC_OIDC_ENDPOINT = env("OIDC_ENDPOINT", "https://auth.galaxybrain.co")
SOCIAL_AUTH_OIDC_KEY = env("OIDC_CLIENT_ID", "")
SOCIAL_AUTH_OIDC_SECRET = env("OIDC_CLIENT_SECRET", "")
SOCIAL_AUTH_OIDC_AUTHORIZATION_URL = env("OIDC_AUTHORIZATION_URL", "")
SOCIAL_AUTH_OIDC_ACCESS_TOKEN_URL = env("OIDC_TOKEN_URL", "")
SOCIAL_AUTH_OIDC_USERINFO_URL = env("OIDC_USERINFO_URL", "")
SOCIAL_AUTH_OIDC_JWKS_URI = env("OIDC_JWKS_URL", "")
SOCIAL_AUTH_OIDC_SCOPE = ["openid", "email", "profile", "groups"]
SOCIAL_AUTH_OIDC_IGNORE_DEFAULT_SCOPE = True
SOCIAL_AUTH_OIDC_GROUPS_KEY = "groups"
SOCIAL_AUTH_OIDC_GROUPS_MISSING_AS_EMPTY = True
SOCIAL_AUTH_OIDC_USE_PKCE = True
SOCIAL_AUTH_TRAILING_SLASH = False
SOCIAL_AUTH_REDIRECT_IS_HTTPS = not DEBUG
SOCIAL_AUTH_SANITIZE_REDIRECTS = True
SOCIAL_AUTH_LOGIN_REDIRECT_URL = "/admin/"
SOCIAL_AUTH_NEW_USER_REDIRECT_URL = "/admin/"
SOCIAL_AUTH_NEW_ASSOCIATION_REDIRECT_URL = "/admin/"
SOCIAL_AUTH_LOGIN_ERROR_URL = "/"
SOCIAL_AUTH_URL_NAMESPACE = "social"
OIDC_ADMIN_GROUPS = [
    group.strip()
    for group in env("OIDC_ADMIN_GROUPS", "admins").split(",")
    if group.strip()
]
SOCIAL_AUTH_PIPELINE = (
    "social_core.pipeline.social_auth.social_details",
    "social_core.pipeline.social_auth.social_names",
    "social_core.pipeline.social_auth.social_uid",
    "social_core.pipeline.social_auth.auth_allowed",
    "social_core.pipeline.social_auth.social_user",
    "social_core.pipeline.social_auth.associate_by_email",
    "social_core.pipeline.user.get_username",
    "social_core.pipeline.user.create_user",
    "social_core.pipeline.social_auth.associate_user",
    "social_core.pipeline.social_auth.load_extra_data",
    "social_core.pipeline.user.user_details",
    "coolreader.oidc.grant_admin",
)

LOGIN_URL = "/login"
LOGIN_REDIRECT_URL = "/"
LOGIN_REDIRECT_URL_FAILURE = "/login"
LOGOUT_REDIRECT_URL = "/"

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in env("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "whitenoise.runserver_nostatic",
    "social_django",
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
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "social_django.middleware.SocialAuthExceptionMiddleware",
]

AUTHENTICATION_BACKENDS = (
    "social_core.backends.open_id_connect.OpenIdConnectAuth",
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
