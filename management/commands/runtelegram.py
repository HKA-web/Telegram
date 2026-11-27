import json
import logging
import os
import subprocess
from pathlib import Path

from django.core.management.base import BaseCommand
from telegram import settings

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

    def handle(self, *args, **kwargs):
        mode = (kwargs.get('mode') or settings.MODE or 'polling').lower()
        self.stdout.write(f'{os.linesep}>> {self.help} (Mode: {mode}) <<{os.linesep}{os.linesep}')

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
        subprocess.run(cmd, check=False)
