import json
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, RequestFactory

from telegram.views.webhook import WebhookView


class TelegramWebhookViewTest(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_webhook_get(self):
        request = self.factory.get('/telegram/webhook/')
        response = WebhookView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'ok')

    @patch('telegram.signals.webhook.send')
    def test_webhook_post_dispatches_signal(self, mock_send):
        payload = {'event': 'message', 'session': 'bot1', 'data': {'text': 'hi'}}
        request = self.factory.post(
            '/telegram/webhook/',
            data=json.dumps(payload),
            content_type='application/json',
        )
        response = WebhookView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        mock_send.assert_called_once()
