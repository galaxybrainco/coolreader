from coolreader.settings import *  # noqa: F401,F403

DEBUG = False
ALLOWED_HOSTS = ["*"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

INSTALLED_APPS = [  # noqa: F405
    app for app in INSTALLED_APPS if app != "whitenoise.runserver_nostatic"  # noqa: F405
]
MIDDLEWARE = [mw for mw in MIDDLEWARE if "whitenoise" not in mw]  # noqa: F405
