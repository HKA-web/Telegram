import logging
from django.db import models
from django.db.models import signals
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _

from core.fields import ShortUUIDField, StatusField
from core.models import Base
from telegram import settings

logger = logging.getLogger(__name__)


class Inbox(Base):
    inbox_id = ShortUUIDField(
        length=25,
        max_length=100,
        primary_key=True,
        verbose_name=_('inbox id'),
        help_text=_('Used for identity'),
    )
    message = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('message'),
        help_text=_('Used for content'),
    )
    message_type = models.CharField(
        max_length=50,
        default='text',
        verbose_name=_('message type'),
        help_text=_('Used for detect type'),
    )
    inbox_by = models.CharField(
        max_length=100,
        verbose_name=_('inbox by'),
        help_text=_('Telegram chat_id sender'),
    )
    inbox_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_('inbox date'),
        help_text=_('Used for tracking inbox date'),
    )
    is_processed = models.BooleanField(
        default=False,
        verbose_name=_('is processed'),
        help_text=_('Used for detect inbox is processed'),
    )
    data = models.JSONField(
        default=dict,
        verbose_name=_('data'),
        help_text=_('Used for data value'),
    )
    session_id = models.CharField(
        max_length=25,
        blank=True,
        null=True,
        verbose_name=_('session'),
        help_text=_('Used for linked key'),
    )
    status = StatusField(transition=False)

    class Meta:
        managed = False
        db_table = u'"{}"."inbox"'.format(settings.SCHEMA)
        verbose_name = _('Inbox')
        permissions = []

    @property
    def session(self):
        if self.session_id:
            from telegram.models import Session
            return Session.objects.using(settings.get_db()).filter(pk=self.session_id).first()
        return None


@receiver(signals.post_save, sender=Inbox)
def on_inbox_created(sender, instance: Inbox, created, **kwargs):
    if instance and created and not instance.is_processed:
        try:
            from telegram.tasks import process_inbox
            process_inbox(instance)
        except Exception as e:
            logger.warning(f"Huey enqueue inbox error ({e}), processing directly.")
            try:
                from telegram.tasks.inbox import process_inbox_sync
                process_inbox_sync(instance)
            except Exception as sync_err:
                logger.error(f"Direct inbox processing error: {sync_err}")
