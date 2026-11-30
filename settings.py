import logging
import sys

from django.conf import settings as djangosettings
from telegram.apps import ApplicationConfig

logger = logging.getLogger(__name__)

DEFAULTS = dict(
    SECRET_KEY=str(getattr(djangosettings, 'SECRET_KEY', '')),
    SCHEMA=ApplicationConfig.name,
    WEBHOOK_URL=getattr(djangosettings, 'TELEGRAM.WEBHOOK_URL', 'http://127.0.0.1:8008/telegram/webhook/'),
    PUBLIC_WEBHOOK_URL=getattr(djangosettings, 'TELEGRAM.PUBLIC_WEBHOOK_URL', ''),
    HOST=getattr(djangosettings, 'TELEGRAM.HOST', '127.0.0.1'),
    PORT=getattr(djangosettings, 'TELEGRAM.PORT', 3003),
    MODE=getattr(djangosettings, 'TELEGRAM.MODE', 'polling'),
    OUTBOX=dict(
        RETRY=3,
        DELAY=5,
        RETRY_BLAST=True,
        BATCH_SIZE=50,
    ),
)
__all__ = list(DEFAULTS) + ['get_db']


def get_db():
    """Return 'TELEGRAM' database alias if configured, otherwise 'default'."""
    return 'TELEGRAM' if 'TELEGRAM' in getattr(djangosettings, 'DATABASES', {}) else 'default'


def load():
    module = sys.modules[__name__]
    for name, default in DEFAULTS.items():
        setattr(module, name, getattr(djangosettings, ApplicationConfig.name.upper(), {}).get(name, default))


load()
