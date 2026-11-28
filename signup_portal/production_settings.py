# pylint: disable=wildcard-import,unused-wildcard-import

from os import environ

from .settings import *

SECRET_KEY = environ["DJANGO_SECRET_KEY"]

DEBUG = False

ALLOWED_HOSTS = [
    "prihlasky.strom.sk",
]

USE_X_FORWARDED_HOST = True

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "signups",
        "USER": "signups",
    }
}

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": "smtp-relay.gmail.com",
            "port": 587,
            "use_tls": True,
        },
    },
}

DEFAULT_FROM_EMAIL = "noreply@strom.sk"
SERVER_EMAIL = DEFAULT_FROM_EMAIL

ADMINS = [
    '"Martin Mihálik" <mihalik@strom.sk>',
    '"Peter Kovács" <kovacs@strom.sk>',
]

STATIC_ROOT = BASE_DIR / "static"
