import logging
from core.apis.viewsets import DevExtremeModelViewSet
from telegram import settings
from telegram.models import Inbox
from telegram.apis.serializers.inbox import InboxSerializer

logger = logging.getLogger(__name__)


class InboxViewSet(DevExtremeModelViewSet):
    permission_classes = []
    serializer_class = InboxSerializer
    queryset = Inbox.objects.using(settings.get_db()).all()
