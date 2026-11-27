import logging
from core.apis.datetime import DateTimeModelSerializer
from library.restframeworkflexfields import FlexFieldsModelSerializer
from telegram.models import Sent

logger = logging.getLogger(__name__)


class SentSerializer(FlexFieldsModelSerializer, DateTimeModelSerializer):
    class Meta:
        model = Sent
        fields = [
            'base64pk',
            'sent_id',
            'template_id',
            'message',
            'message_type',
            'sent_for',
            'sent_date',
            'prepare_date',
            'retry',
            'scheduled',
            'scheduled_date',
            'is_interactive',
            'is_answered',
            'answered_date',
            'data',
            'session_id',
            'status',
            'created',
            'modified',
            'read_only',
            'enable',
            'properties',
            'description',
        ]
        extra_kwargs = {
            'base64pk': {'required': False},
            'sent_id': {'required': False},
        }
