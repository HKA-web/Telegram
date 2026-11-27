from telegram.apis.views.credential import CredentialViewSet
from telegram.apis.views.session import SessionViewSet
from telegram.apis.views.inbox import InboxViewSet
from telegram.apis.views.outbox import OutboxViewSet
from telegram.apis.views.sent import SentViewSet
from telegram.apis.views.template import TemplateViewSet

__all__ = [
    CredentialViewSet,
    SessionViewSet,
    InboxViewSet,
    OutboxViewSet,
    SentViewSet,
    TemplateViewSet,
]
