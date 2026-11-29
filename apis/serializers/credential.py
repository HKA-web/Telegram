import logging
from core.apis.datetime import DateTimeModelSerializer
from library.restframeworkflexfields import FlexFieldsModelSerializer
from telegram import settings
from telegram.models import Credential

logger = logging.getLogger(__name__)


class CredentialSerializer(FlexFieldsModelSerializer, DateTimeModelSerializer):
    class Meta:
        model = Credential
        fields = [
            'base64pk',
            'credential_id',
            'session_id',
            'bot_token',
            'webhook_secret',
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
            'credential_id': {'required': False},
            'webhook_secret': {'required': False, 'allow_null': True, 'allow_blank': True},
            'bot_token': {'write_only': True},
        }

    def create(self, validated_data):
        using_db = validated_data.pop('using', settings.get_db())
        return Credential.objects.using(using_db).create(**validated_data)

    def update(self, instance, validated_data):
        using_db = validated_data.pop('using', settings.get_db())
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save(using=using_db)
        return instance
