import json
import logging

from asgiref.sync import async_to_sync
from channels.generic.websocket import JsonWebsocketConsumer
from prodict import Prodict

from telegram import signals

logger = logging.getLogger(__name__)


class WebhookConsumer(JsonWebsocketConsumer):
    def connect(self):
        self.group_name = 'telegram_webhooks'
        async_to_sync(self.channel_layer.group_add)(
            self.group_name,
            self.channel_name,
        )
        self.accept()
        logger.info('[TELEGRAM WS] WebSocket Connected')

    def receive_json(self, content):
        logger.info(f"[TELEGRAM WS] Data masuk: {content.get('event')}")
        signals.webhook.send(
            sender=self.__class__.__name__,
            request=Prodict(body=json.dumps(content)),
        )

    def send_data(self, event):
        self.send(text_data=event['data'])
