import dj_database_url
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

from coolreader.settings import *  # noqa

DEBUG = False
TEMPLATE_DEBUG = DEBUG
DATABASES["default"] = dj_database_url.parse(get_env_variable("DATABASE_URL"))  # noqa
SECRET_KEY = get_env_variable("SECRET_KEY")  # noqa

ALLOWED_HOSTS = ["localhost", "127.0.0.1", ".herokuapp.com", ".coolreader.app"]

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [get_env_variable("REDIS_URL")]},
    }
}


sentry_sdk.init(
    dsn=get_env_variable("SENTRY_DSN"),
    integrations=[DjangoIntegration()],
    # If you wish to associate users to errors (assuming you are using
    # django.contrib.auth) you may enable sending PII data.
    send_default_pii=True,
)
