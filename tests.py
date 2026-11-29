import json
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, RequestFactory

from telegram.management.commands.runtelegram import start_db_sessions, wait_for_engine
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


class TelegramAutoStartTest(SimpleTestCase):
    @patch('telegram.management.commands.runtelegram.requests.get')
    def test_wait_for_engine_success(self, mock_get):
        mock_get.return_value = MagicMock(status_code=200)
        self.assertTrue(wait_for_engine('http://127.0.0.1:3003', timeout=1, interval=0.01))
        mock_get.assert_called_once()

    @patch('telegram.management.commands.runtelegram.Session')
    def test_start_db_sessions_starts_active_and_skips_errors(self, mock_session_cls):
        s_ok = MagicMock()
        s_ok.session_id = 'bot_ok'
        s_ok.start.return_value = {'username': 'ok_bot', 'mode': 'polling'}

        s_err = MagicMock()
        s_err.session_id = 'bot_no_cred'
        s_err.start.side_effect = ValueError('missing token')

        qs = mock_session_cls.objects.using.return_value.filter.return_value
        qs.exclude.return_value = [s_ok, s_err]

        started = start_db_sessions(default_mode='polling')
        self.assertEqual(started, 1)
        s_ok.start.assert_called_once_with(default_mode='polling')
        s_err.start.assert_called_once_with(default_mode='polling')
