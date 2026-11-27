import logging

import library.djangohuey as huey
from telegram.apps import ApplicationConfig
from telegram import settings
from telegram.models import Inbox

logger = logging.getLogger(__name__)


def process_inbox_sync(inbox: Inbox):
    """Mark inbox as processed (hook point for custom bot command handlers)."""
    if inbox and not inbox.is_processed:
        db = settings.get_db()
        inbox.is_processed = True
        inbox.save(using=db, update_fields=['is_processed'])


@huey.db_task(name='Telegram Process Inbox Task', queue=ApplicationConfig.name)
def process(inbox: Inbox):
    process_inbox_sync(inbox)
