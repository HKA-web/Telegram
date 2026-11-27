import logging
from core.apis.viewsets import DevExtremeModelViewSet
from telegram import settings
from telegram.models import Template
from telegram.apis.serializers.template import TemplateSerializer

logger = logging.getLogger(__name__)


class TemplateViewSet(DevExtremeModelViewSet):
    permission_classes = []
    serializer_class = TemplateSerializer
    queryset = Template.objects.using(settings.get_db()).all()
