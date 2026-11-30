import json
import logging
from datetime import datetime
from http import HTTPStatus

import requests
from django.db import models
from django.db.models import signals
from django.dispatch import receiver
from django.utils import timezone
from django.utils.timezone import make_aware
from django.utils.translation import gettext_lazy as _

from core.fields import ShortUUIDField, StatusField
from core.models import Base
from core.utils import ShortUUID
from telegram import settings

logger = logging.getLogger(__name__)


class Outbox(Base):
    outbox_id = ShortUUIDField(
        length=25,
        max_length=100,
        primary_key=True,
        verbose_name=_('outbox id'),
        help_text=_('Used for identity'),
    )
    sent_id = ShortUUIDField(
        length=25,
        max_length=100,
        verbose_name=_('sent id'),
        help_text=_('Used for identity when message is sent'),
    )
    template_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_('template'),
        help_text=_('Used for linked key'),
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
    outbox_for = models.CharField(
        max_length=100,
        verbose_name=_('outbox for'),
        help_text=_('Telegram chat_id target'),
    )
    prepare_date = models.DateTimeField(
        default=timezone.now,
        verbose_name=_('prepare date'),
        help_text=_('Used for tracking begin outbox prepared'),
    )
    retry = models.IntegerField(
        default=0,
        verbose_name=_('retry'),
        help_text=_('Used for retry send outbox'),
    )
    scheduled = models.BooleanField(
        default=False,
        verbose_name=_('scheduled'),
        help_text=_('Used for scheduled message'),
    )
    scheduled_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_('scheduled date'),
        help_text=_('Used for scheduled message send date'),
    )
    is_interactive = models.BooleanField(
        default=False,
        verbose_name=_('is interactive'),
        help_text=_('Used for message is required answer'),
    )
    is_answered = models.BooleanField(
        default=False,
        verbose_name=_('is answered'),
        help_text=_('Used for message is answered'),
    )
    answered_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_('answered date'),
        help_text=_('Used for message answered date'),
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
        db_table = u'"{}"."outbox"'.format(settings.SCHEMA)
        verbose_name = _('Outbox')
        permissions = []

    @property
    def session(self):
        if self.session_id:
            from telegram.models import Session
            return Session.objects.using(settings.get_db()).filter(pk=self.session_id).first()
        return None

    @property
    def template(self):
        if getattr(self, 'template_id', None):
            from telegram.models import Template
            return Template.objects.using(settings.get_db()).filter(pk=self.template_id).first()
        return None

    def render(self):
        if self.template and self.template.session not in (self.session,):
            from telegram.models import Template
            raise Template.DoesNotExist('Template matching query does not exist')
        if self.template and not self.message:
            from django.template import Template as DjangoTemplate, Context
            ctx = dict(self.data or {}, **(self.properties or {}))
            setattr(self, 'message', DjangoTemplate(self.template.template).render(Context(ctx)))

    def send(self, once=False):
        from telegram.models import Sent
        db = settings.get_db()
        self.refresh_from_db(using=db)

        text_content = self.message or ''
        try:
            parsed = json.loads(self.message)
            if isinstance(parsed, dict):
                text_content = parsed.get('text') or parsed.get('message') or parsed.get('body') or self.message
            elif isinstance(parsed, list) and len(parsed) > 0 and isinstance(parsed[0], dict):
                text_content = parsed[0].get('text') or parsed[0].get('message') or self.message
        except Exception:
            text_content = self.message or ''

        host = getattr(settings, 'HOST', '127.0.0.1') or '127.0.0.1'
        port = getattr(settings, 'PORT', 3003) or 3003
        base_url = f"http://{host}:{port}"
        if self.session and not self.session.premised and self.session.server:
            base_url = self.session.server.rstrip('/')

        data_dict = self.data if isinstance(self.data, dict) else {}
        props_dict = self.properties if isinstance(self.properties, dict) else {}

        payload = {
            'session': self.session_id,
            'chatId': self.outbox_for,
        }
        if data_dict.get('parse_mode') or props_dict.get('parse_mode'):
            payload['parse_mode'] = data_dict.get('parse_mode') or props_dict.get('parse_mode')
        if data_dict.get('reply_to') or props_dict.get('reply_to'):
            payload['reply_to'] = data_dict.get('reply_to') or props_dict.get('reply_to')
        if data_dict.get('reply_markup'):
            payload['reply_markup'] = data_dict.get('reply_markup')

        endpoint = f"{base_url}/api/sendText"
        if self.message_type in ('image', 'photo'):
            endpoint = f"{base_url}/api/sendImage"
            payload['file'] = {'url': data_dict.get('url', '')}
            payload['caption'] = text_content
        elif self.message_type in ('file', 'document'):
            endpoint = f"{base_url}/api/sendFile"
            payload['file'] = {
                'url': data_dict.get('url', ''),
                'filename': data_dict.get('filename', 'document'),
            }
            payload['caption'] = text_content
        else:
            payload['text'] = text_content

        try:
            logger.info(f"[TELEGRAM OUTBOX SEND] POST {endpoint} -> {self.outbox_for} (Session: {self.session_id})")
            response = requests.post(endpoint, json=payload, timeout=30)

            if response.status_code in (HTTPStatus.OK, HTTPStatus.CREATED):
                res = response.json()
                if res.get('success'):
                    msg_id = res.get('id') or self.sent_id or ShortUUID().random(length=25)
                    sent_to = res.get('to') or self.outbox_for
                    ts = res.get('timestamp')
                    sent_date = timezone.now()
                    if ts:
                        try:
                            sent_date = make_aware(datetime.fromtimestamp(int(ts)))
                        except Exception:
                            sent_date = timezone.now()

                    value = dict(
                        template_id=self.template_id,
                        message=text_content,
                        message_type=self.message_type or 'text',
                        sent_for=sent_to,
                        sent_date=sent_date,
                        prepare_date=self.prepare_date or timezone.now(),
                        retry=self.retry,
                        scheduled=self.scheduled,
                        scheduled_date=self.scheduled_date,
                        is_interactive=self.is_interactive,
                        is_answered=self.is_answered,
                        answered_date=self.answered_date,
                        session_id=self.session_id,
                        data=res,
                        properties=dict(props_dict, outbox=self.pk),
                    )
                    sent, _ = Sent.objects.using(db).get_or_create(pk=msg_id, defaults=value)

                    try:
                        from telegram import signals as telegram_signals
                        telegram_signals.message_sent.send(
                            sender=self.__class__,
                            instance=sent,
                            outbox=self,
                            result=res,
                        )
                    except Exception as sig_err:
                        logger.error(f"Error triggering message_sent signal: {sig_err}")

                    self.delete(using=db, soft=False)
            else:
                try:
                    err_json = response.json()
                except Exception:
                    err_json = {'status_code': response.status_code, 'text': response.text}
                logger.error(f"[TELEGRAM OUTBOX FAILED] HTTP {response.status_code}: {err_json}")
                self.data = dict(data_dict, error=err_json)
                self.save(using=db, update_fields=['data'])

                try:
                    from telegram import signals as telegram_signals
                    telegram_signals.message_failed.send(
                        sender=self.__class__,
                        instance=self,
                        error=err_json,
                    )
                except Exception as sig_err:
                    logger.error(f"Error triggering message_failed signal: {sig_err}")

        except Exception as e:
            logger.error(f"[TELEGRAM OUTBOX EXCEPTION] {self.pk}: {e}", exc_info=True)
            self.data = dict(data_dict, error=str(e))
            self.save(using=db, update_fields=['data'])

        return self


@receiver(signals.pre_save, sender=Outbox)
def on_outbox_create(sender, instance: Outbox, **kwargs):
    if instance and instance._state.adding:
        instance.render()


@receiver(signals.post_save, sender=Outbox)
def on_outbox_created(sender, instance: Outbox, created, **kwargs):
    if instance and created and not instance.scheduled:
        try:
            from telegram.tasks import process_outbox
            process_outbox(instance)
        except Exception as e:
            logger.warning(f"Huey enqueue error ({e}), processing outbox directly.")
            instance.send()
