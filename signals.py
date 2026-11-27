import json
import logging
from datetime import datetime, timezone as dt_timezone
from django import dispatch
from django.dispatch import receiver
from django.utils import timezone

from telegram import settings
from telegram.models import Inbox, Session

logger = logging.getLogger(__name__)

webhook = dispatch.Signal()
message_sent = dispatch.Signal()
message_failed = dispatch.Signal()


def _parse_payload(request):
    """Parse request.body whether it is a dict, str, or bytes."""
    if hasattr(request, 'body'):
        raw = request.body
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, (str, bytes)):
            try:
                return json.loads(raw)
            except Exception:
                return {}
    elif isinstance(request, dict):
        return request
    return {}


@receiver(webhook)
def on_connection_status(sender, request, **kwargs):
    try:
        body = _parse_payload(request)
        event = body.get('event')
        if event in ('connection.open', 'connection.close'):
            session_id = str(body.get('session') or '').strip()
            status_text = 'CONNECTED' if event == 'connection.open' else 'DISCONNECTED'
            logger.info(f"[TELEGRAM STATUS] Session {session_id} is {status_text}")

            db = settings.get_db()
            session_obj = Session.objects.using(db).filter(session_id=session_id).first()
            if session_obj:
                data = dict(session_obj.data or {})
                if event == 'connection.open' and isinstance(body.get('data'), dict):
                    user = body['data'].get('user')
                    if user:
                        data['user'] = user
                        if user.get('username'):
                            session_obj.username = user['username']
                session_obj.status = status_text
                session_obj.data = data
                session_obj.save(using=db, update_fields=['status', 'data', 'username'])
    except Exception as e:
        logger.error(f"Error on_connection_status: {e}")


@receiver(webhook)
def on_message_received(sender, request, **kwargs):
    try:
        body = _parse_payload(request)
        event = body.get('event')
        if event not in ('message', 'callback_query'):
            return

        session_id = str(body.get('session') or '').strip()
        data = body.get('data') if isinstance(body.get('data'), dict) else {}
        chat_id = str(data.get('chat_id') or '')
        text = data.get('text') or ''
        msg_type = data.get('message_type') or 'text'
        ts = data.get('date')

        inbox_date = timezone.now()
        if ts:
            try:
                inbox_date = datetime.fromtimestamp(int(ts), tz=dt_timezone.utc)
            except Exception:
                inbox_date = timezone.now()

        db = settings.get_db()
        Inbox.objects.using(db).create(
            session_id=session_id,
            message=text,
            message_type=msg_type,
            inbox_by=chat_id,
            inbox_date=inbox_date,
            data=data,
            status='RECEIVED',
        )
    except Exception as e:
        logger.error(f"Error on_message_received: {e}", exc_info=True)
