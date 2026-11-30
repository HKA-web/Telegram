import json
import logging
import os
import subprocess
import time
from pathlib import Path

import requests
from django.core.management.base import BaseCommand
from telegram import settings
from telegram.models import Session

logger = logging.getLogger(__name__)
cwd = Path(__file__).resolve().parent.parent.parent


def flatten_dict(d, parent_key='', sep='_'):
    items = {}
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}".upper() if parent_key else k.upper()
        if isinstance(v, dict):
            items.update(flatten_dict(v, new_key, sep=sep))
        elif isinstance(v, list):
            items[new_key] = json.dumps(v)
        else:
            items[new_key] = str(v)
    return items


def wait_for_engine(base_url, timeout=15, interval=0.5):
    """Poll the Node.js engine /api/health endpoint until it responds 200 OK or timeout expires."""
    deadline = time.monotonic() + timeout
    health_url = f"{base_url.rstrip('/')}/api/health"
    while time.monotonic() < deadline:
        try:
            resp = requests.get(health_url, timeout=2)
            if resp.status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(interval)
    return False


def start_db_sessions(default_mode='polling', stdout=None):
    """Load enabled non-stopped Telegram sessions from DB and start them on the Node.js engine."""
    db = settings.get_db()
    sessions = Session.objects.using(db).filter(
        enable=True,
        is_removed=False,
    ).exclude(status__in=['STOPPED', 'DISCONNECTED'])

    started = 0
    for session in sessions:
        try:
            res = session.start(default_mode=default_mode)
            started += 1
            msg = f"[AUTO-START] Session '{session.session_id}' (@{res.get('username', '-')}) started ({res.get('mode')})"
            logger.info(msg)
            if stdout:
                stdout.write(msg)
        except Exception as e:
            err_msg = f"[AUTO-START FAILED] Session '{session.session_id}': {e}"
            logger.error(err_msg)
            if stdout:
                stdout.write(err_msg)
    return started


class Command(BaseCommand):
    help = 'Management command to run telegram grammy bot engine'

    def add_arguments(self, parser):
        parser.add_argument(
            '--mode',
            type=str,
            choices=['polling', 'webhook'],
            default=None,
            help='Mode penerimaan update Telegram (polling atau webhook)',
        )
        parser.add_argument(
            '--no-autoload',
            action='store_true',
            default=False,
            help='Jangan otomatis menyalakan sesi aktif dari tabel telegram.session saat startup',
        )
        parser.add_argument(
            '--autoload-only',
            action='store_true',
            default=False,
            help='Hanya tunggu engine healthy lalu muat sesi aktif dari DB (untuk Docker worker)',
        )

    def handle(self, *args, **kwargs):
        mode = (kwargs.get('mode') or settings.MODE or 'polling').lower()
        no_autoload = bool(kwargs.get('no_autoload', False))
        autoload_only = bool(kwargs.get('autoload_only', False))
        self.stdout.write(f'{os.linesep}>> {self.help} (Mode: {mode}) <<{os.linesep}{os.linesep}')

        host = getattr(settings, 'HOST', '127.0.0.1') or '127.0.0.1'
        base_url = f"http://{host}:{settings.PORT}"

        if autoload_only:
            if wait_for_engine(base_url, timeout=30):
                count = start_db_sessions(default_mode=mode, stdout=self.stdout)
                self.stdout.write(f'Auto-start selesai: {count} sesi aktif dimuat dari database.')
            else:
                self.stdout.write(f'Engine ({base_url}) tidak merespons /api/health tepat waktu; auto-start dilewati.')
            return

        merged_settings = {}
        for key in dir(settings):
            if key.isupper():
                merged_settings[key] = getattr(settings, key)

        env_for_node = flatten_dict(merged_settings)
        for k, v in env_for_node.items():
            os.environ[k] = v

        node_bin = os.path.join(
            settings.djangosettings.BASE_DIR.absolute(),
            'bin', 'nodejs', 'node.exe' if os.name == 'nt' else 'node',
        )
        if not os.path.exists(node_bin):
            node_bin = 'node'

        engine_entry = os.path.join(cwd, 'engine', 'grammy', 'src', 'index.js')
        cmd = [
            node_bin,
            engine_entry,
            f'--port={settings.PORT}',
            f'--mode={mode}',
            f'--webhook.url={settings.WEBHOOK_URL}',
        ]
        if settings.PUBLIC_WEBHOOK_URL:
            cmd.append(f'--publicWebhookUrl={settings.PUBLIC_WEBHOOK_URL}')

        self.stdout.write(f'Starting: {" ".join(cmd)}')
        proc = subprocess.Popen(cmd)

        try:
            if not no_autoload:
                if wait_for_engine(base_url):
                    count = start_db_sessions(default_mode=mode, stdout=self.stdout)
                    self.stdout.write(f'Auto-start selesai: {count} sesi aktif dimuat dari database.')
                else:
                    self.stdout.write('Engine tidak merespons /api/health tepat waktu; auto-start dilewati.')

            proc.wait()
        except KeyboardInterrupt:
            self.stdout.write('Menghentikan Telegram Engine...')
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
