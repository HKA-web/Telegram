import logging
from core.apis.viewsets import DevExtremeModelViewSet
from telegram import settings
from telegram.models import Sent
from telegram.apis.serializers.sent import SentSerializer

logger = logging.getLogger(__name__)


class SentViewSet(DevExtremeModelViewSet):
    permission_classes = []
    serializer_class = SentSerializer
    queryset = Sent.objects.using(settings.get_db()).all()
