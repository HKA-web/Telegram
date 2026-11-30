import logging
import requests
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.fields import ShortUUIDField, StatusField
from core.models import Base
from telegram import settings

logger = logging.getLogger(__name__)


class Session(Base):
    session_id = ShortUUIDField(
        length=25,
        primary_key=True,
        verbose_name=_('session id'),
        help_text=_('Used for identity'),
    )
    session_name = models.CharField(
        max_length=255,
        verbose_name=_('session name'),
        help_text=_('Used for view'),
    )
    username = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_('username'),
        help_text=_('Telegram bot username'),
    )
    mode = models.CharField(
        max_length=20,
        default='polling',
        verbose_name=_('mode'),
        help_text=_('polling or webhook'),
    )
    data = models.JSONField(
        default=dict,
        verbose_name=_('data'),
        help_text=_('Used for data value'),
    )
    premised = models.BooleanField(
        default=True,
        verbose_name=_('premised'),
        help_text=_('Used for telegram engine on premise server'),
    )
    server = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_('server'),
        help_text=_('Used for url server if not premised'),
    )
    status = StatusField(transition=False)

    class Meta:
        managed = False
        db_table = u'"{}"."session"'.format(settings.SCHEMA)
        verbose_name = _('Session')
        permissions = []

    @property
    def credential(self):
        from telegram.models import Credential
        return Credential.objects.using(settings.get_db()).filter(
            session_id=self.session_id,
            enable=True,
            is_removed=False,
        ).first()

    def get_engine_url(self):
        if not self.premised and self.server:
            return self.server.rstrip('/')
        host = getattr(settings, 'HOST', '127.0.0.1') or '127.0.0.1'
        port = getattr(settings, 'PORT', 3003) or 3003
        return f"http://{host}:{port}"

    def start(self, default_mode=None):
        """Start this bot session on the Telegram Node.js engine using its stored credential."""
        cred = self.credential
        if not cred or not cred.bot_token:
            raise ValueError(f"Active credential/bot_token not found for session '{self.session_id}'")
        url = f"{self.get_engine_url()}/api/session/start"
        payload = {
            'session': self.session_id,
            'token': cred.bot_token,
            'mode': (self.mode or default_mode or getattr(settings, 'MODE', 'polling') or 'polling').lower(),
        }
        resp = requests.post(url, json=payload, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def stop(self):
        """Stop this bot session on the Telegram Node.js engine."""
        url = f"{self.get_engine_url()}/api/session/stop"
        resp = requests.post(url, json={'session': self.session_id}, timeout=15)
        resp.raise_for_status()
        return resp.json()
