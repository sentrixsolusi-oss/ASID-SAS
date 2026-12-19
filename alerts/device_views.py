from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from .device_auth import authenticate_device_request
from .models import Alert
from .views import KINDS


@require_GET
def device_status(request):

    if not authenticate_device_request(request):
        return JsonResponse({
            'ok': False,
            'message': 'Unauthorized device'
        }, status=401)

    return JsonResponse({
        'ok': True,
        'system': 'ASID Security Alert System',
        'version': '2.0',
        'status': 'Connected',
        'server_time': timezone.localtime(
            timezone.now()
        ).isoformat()
    })


@require_GET
def device_queue(request):

    if not authenticate_device_request(request):
        return JsonResponse({
            'ok': False,
            'message': 'Unauthorized device'
        }, status=401)

    alerts = Alert.objects.exclude(
        status='Completed'
    ).order_by('created')

    data = []

    for alert in alerts:

        if alert.kind not in KINDS:
            continue

        name, voice = KINDS[alert.kind]

        data.append({
            'id': alert.pk,
            'kind': alert.kind,
            'name': name,
            'voice': voice,
            'status': alert.status,
            'time': timezone.localtime(
                alert.created
            ).strftime('%H:%M:%S')
        })

    return JsonResponse({
        'ok': True,
        'total': len(data),
        'alerts': data
    })

import json

from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .services import broadcast_status_update


@csrf_exempt
@require_POST
def device_action(request):

    if not authenticate_device_request(request):
        return JsonResponse({
            'ok': False,
            'message': 'Unauthorized device'
        }, status=401)

    try:
        data = json.loads(request.body)

        if not isinstance(data, dict):
            raise ValueError()

        alert_id = int(data.get('id'))
        action = data.get('action')

        if alert_id <= 0:
            raise ValueError()

    except (ValueError, TypeError, OverflowError):

        return JsonResponse({
            'ok': False,
            'message': 'Invalid request data'
        }, status=400)

    now = timezone.now()

    with transaction.atomic():

        alert = Alert.objects.filter(pk=alert_id)

        if action == 'ack':

            updated = alert.filter(
                status='Waiting'
            ).update(
                status='Acknowledged',
                acknowledged=now
            )

            new_status = 'Acknowledged'

        elif action == 'complete':

            # Auto-close is intentionally idempotent. A retry after a
            # timeout must not turn an already completed request into 409.
            if alert.filter(status='Completed').exists():
                return JsonResponse({
                    'ok': True,
                    'id': alert_id,
                    'status': 'Completed'
                })

            updated = alert.filter(
                status__in=('Waiting', 'Acknowledged')
            ).update(
                status='Completed',
                completed=now
            )

            new_status = 'Completed'

        else:

            return JsonResponse({
                'ok': False,
                'message': 'Invalid action'
            }, status=400)

        if not updated:

            return JsonResponse({
                'ok': False,
                'message': 'Request not found or status already changed'
            }, status=409)

        transaction.on_commit(
            lambda: broadcast_status_update(
                alert_id,
                new_status
            )
        )

    return JsonResponse({
        'ok': True,
        'id': alert_id,
        'status': new_status
    })
