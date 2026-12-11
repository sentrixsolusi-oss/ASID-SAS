from django.urls import path

from .consumers import (
    SecurityAlertConsumer,
    DeviceAlertConsumer
)

websocket_urlpatterns = [

    path(
        'ws/security/',
        SecurityAlertConsumer.as_asgi()
    ),

    path(
        'ws/device/',
        DeviceAlertConsumer.as_asgi()
    ),

]