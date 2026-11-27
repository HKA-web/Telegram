import logging
from django.urls import path, include, re_path

from telegram import views

logger = logging.getLogger(__name__)

app_name = 'telegram'
urlpatterns = [
    re_path(r'^webhook/?$', views.WebhookView.as_view(), name='webhook'),
    path('api/', include('telegram.apis.urls'), name='api'),
]
