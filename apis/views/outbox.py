import logging
from core.apis.viewsets import DevExtremeModelViewSet
from telegram import settings
from telegram.models import Outbox
from telegram.apis.serializers.outbox import OutboxSerializer

logger = logging.getLogger(__name__)


class OutboxViewSet(DevExtremeModelViewSet):
    permission_classes = []
    serializer_class = OutboxSerializer
    queryset = Outbox.objects.using(settings.get_db()).all()
