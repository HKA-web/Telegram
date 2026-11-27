import logging
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.fields import ShortUUIDField, StatusField
from core.models import Base

logger = logging.getLogger(__name__)


class Credential(Base):
    """
    Menyimpan kredensial bot Telegram (bot_token, webhook_secret) di skema public.
    """
    credential_id = ShortUUIDField(
        length=25,
        primary_key=True,
        verbose_name=_('credential id'),
        help_text=_('Used for identity'),
    )
    session_id = models.CharField(
        max_length=25,
        unique=True,
        verbose_name=_('session id'),
        help_text=_('Linked telegram session id'),
    )
    bot_token = models.CharField(
        max_length=255,
        verbose_name=_('bot token'),
        help_text=_('Telegram Bot Token from @BotFather'),
    )
    webhook_secret = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_('webhook secret'),
        help_text=_('Optional secret token for webhook verification'),
    )
    status = StatusField(transition=False)

    class Meta:
        managed = False
        db_table = '"public"."telegram_credential"'
        verbose_name = _('Telegram Credential')
        permissions = []
