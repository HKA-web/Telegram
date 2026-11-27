import logging
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.fields import ShortUUIDField, StatusField
from core.models import Base
from telegram import settings

logger = logging.getLogger(__name__)


class Template(Base):
    template_id = ShortUUIDField(
        length=25,
        max_length=100,
        primary_key=True,
        verbose_name=_('template id'),
        help_text=_('Used for identity'),
    )
    template_name = models.CharField(
        max_length=255,
        verbose_name=_('template name'),
        help_text=_('Used for view'),
    )
    template = models.TextField(
        verbose_name=_('template'),
        help_text=_('Django template text'),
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
        db_table = u'"{}"."template"'.format(settings.SCHEMA)
        verbose_name = _('Template')
        permissions = []

    @property
    def session(self):
        if self.session_id:
            from telegram.models import Session
            return Session.objects.using(settings.get_db()).filter(pk=self.session_id).first()
        return None
