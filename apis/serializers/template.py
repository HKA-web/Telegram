import logging
from core.apis.datetime import DateTimeModelSerializer
from library.restframeworkflexfields import FlexFieldsModelSerializer
from telegram import settings
from telegram.models import Template

logger = logging.getLogger(__name__)


class TemplateSerializer(FlexFieldsModelSerializer, DateTimeModelSerializer):
    class Meta:
        model = Template
        fields = [
            'base64pk',
            'template_id',
            'template_name',
            'template',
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
            'template_id': {'required': False},
        }

    def create(self, validated_data):
        using_db = validated_data.pop('using', settings.get_db())
        return Template.objects.using(using_db).create(**validated_data)

    def update(self, instance, validated_data):
        using_db = validated_data.pop('using', settings.get_db())
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save(using=using_db)
        return instance
