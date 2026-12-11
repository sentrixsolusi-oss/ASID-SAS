
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone


logger = logging.getLogger(__name__)


def broadcast_alert(payload):

    try:
        channel_layer = get_channel_layer()

        async_to_sync(channel_layer.group_send)(
            'security_alerts',
            {
                'type': 'security.alert',
                'payload': payload,
            }
        )

    except Exception:
        logger.exception(
            'Failed to broadcast SAS alert'
        )


def broadcast_new_alert(alert, name, voice):

    broadcast_alert({
        'event': 'new_alert',
        'alert': {
            'id': alert.pk,
            'kind': alert.kind,
            'name': name,
            'voice': voice,
            'status': alert.status,
            'time': timezone.localtime(
                alert.created
            ).strftime('%H:%M:%S'),
        }
    })


def broadcast_status_update(alert_id, status):

    broadcast_alert({
        'event': 'status_update',
        'id': alert_id,
        'status': status,
    })
