from django.urls import path, include
from rest_framework import routers

from telegram.apis import views

router = routers.DefaultRouter()
router.register('credential', views.CredentialViewSet, basename='credential')
router.register('session', views.SessionViewSet, basename='session')
router.register('inbox', views.InboxViewSet, basename='inbox')
router.register('outbox', views.OutboxViewSet, basename='outbox')
router.register('sent', views.SentViewSet, basename='sent')
router.register('template', views.TemplateViewSet, basename='template')

app_name = 'api'
urlpatterns = [
    path('', include(router.urls), name='api'),
]
