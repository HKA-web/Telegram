import logging

from django.urls import re_path

from telegram import consumers

logger = logging.getLogger(__name__)

websocket_urlpatterns = [
    re_path(r'^ws/telegram/webhook/$', consumers.WebhookConsumer.as_asgi()),
]
