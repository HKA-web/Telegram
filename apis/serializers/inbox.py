import logging
from core.apis.datetime import DateTimeModelSerializer
from library.restframeworkflexfields import FlexFieldsModelSerializer
from telegram.models import Inbox

logger = logging.getLogger(__name__)


class InboxSerializer(FlexFieldsModelSerializer, DateTimeModelSerializer):
    class Meta:
        model = Inbox
        fields = [
            'base64pk',
            'inbox_id',
            'message',
            'message_type',
            'inbox_by',
            'inbox_date',
            'is_processed',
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
            'inbox_id': {'required': False},
        }
