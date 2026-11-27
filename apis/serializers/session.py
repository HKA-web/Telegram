import logging
from core.apis.datetime import DateTimeModelSerializer
from library.restframeworkflexfields import FlexFieldsModelSerializer
from telegram import settings
from telegram.models import Session

logger = logging.getLogger(__name__)


class SessionSerializer(FlexFieldsModelSerializer, DateTimeModelSerializer):
    class Meta:
        model = Session
        fields = [
            'base64pk',
            'session_id',
            'session_name',
            'username',
            'mode',
            'premised',
            'server',
            'data',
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
            'session_id': {'required': False},
            'username': {'required': False, 'allow_null': True, 'allow_blank': True},
            'mode': {'required': False},
            'server': {'required': False, 'allow_null': True, 'allow_blank': True},
        }

    def create(self, validated_data):
        using_db = validated_data.pop('using', settings.get_db())
        return Session.objects.using(using_db).create(**validated_data)

    def update(self, instance, validated_data):
        using_db = validated_data.pop('using', settings.get_db())
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save(using=using_db)
        return instance
