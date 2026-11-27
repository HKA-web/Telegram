import json
import logging
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from telegram import signals

logger = logging.getLogger(__name__)


@method_decorator(csrf_exempt, name='dispatch')
class WebhookView(View):
    """
    HTTP Webhook Endpoint untuk menerima event dari Telegram Engine (Node.js grammY)
    dan meneruskannya ke signals.webhook.
    """

    def get(self, request, *args, **kwargs):
        return JsonResponse({
            'status': 'ok',
            'service': 'Telegram HTTP Webhook',
            'method': 'POST',
        }, status=200)

    def post(self, request, *args, **kwargs):
        try:
            event_name = 'unknown'
            if request.body:
                try:
                    payload = json.loads(request.body)
                    if isinstance(payload, dict):
                        event_name = payload.get('event', 'unknown')
                except Exception:
                    pass

            logger.info(f"[TELEGRAM WEBHOOK] Event diterima: {event_name}")
            signals.webhook.send(
                sender=self.__class__.__name__,
                request=request,
            )
            return JsonResponse({
                'status': 'success',
                'event': event_name,
                'message': 'Webhook processed successfully',
            }, status=200)
        except Exception as e:
            logger.error(f"[TELEGRAM WEBHOOK ERROR] {e}", exc_info=True)
            return JsonResponse({
                'status': 'error',
                'message': str(e),
            }, status=500)
