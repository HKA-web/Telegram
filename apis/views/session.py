import logging
from core.apis.viewsets import DevExtremeModelViewSet
from telegram import settings
from telegram.models import Session
from telegram.apis.serializers.session import SessionSerializer

logger = logging.getLogger(__name__)


class SessionViewSet(DevExtremeModelViewSet):
    permission_classes = []
    serializer_class = SessionSerializer
    queryset = Session.objects.using(settings.get_db()).all()
