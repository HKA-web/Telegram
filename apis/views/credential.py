import logging
from core.apis.viewsets import DevExtremeModelViewSet
from telegram.models import Credential
from telegram.apis.serializers.credential import CredentialSerializer

logger = logging.getLogger(__name__)


class CredentialViewSet(DevExtremeModelViewSet):
    permission_classes = []
    serializer_class = CredentialSerializer
    queryset = Credential.objects.using('default').all()
