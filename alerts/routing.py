
from django.urls import path

from .consumers import SecurityAlertConsumer


websocket_urlpatterns = [
    path(
        'ws/security/',
        SecurityAlertConsumer.as_asgi()
    ),
]
