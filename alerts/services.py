
import logging
from datetime import timedelta

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import connection, transaction
from django.utils import timezone

from .models import Alert

logger = logging.getLogger(__name__)


def _lock_request_kind(kind):
    if connection.vendor != "postgresql":
        return

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_xact_lock(hashtext(%s))",
            [f"sas-request-kind:{kind}"],
        )


def create_alert(*, kind, name, voice):
    with transaction.atomic():
        _lock_request_kind(kind)
        duplicate = Alert.objects.filter(
            kind=kind,
            created__gte=timezone.now() - timedelta(seconds=30),
        ).exists()
        if duplicate:
            return None

        alert = Alert.objects.create(kind=kind)
        transaction.on_commit(
            lambda: broadcast_new_alert(alert, name, voice)
        )
        return alert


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
