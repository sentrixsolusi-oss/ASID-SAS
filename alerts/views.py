
import os
import secrets
from datetime import timedelta

from django.shortcuts import render, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.utils import timezone
from django.db import connection, transaction
from django.utils.crypto import salted_hmac

from .models import Alert

from .services import (
    broadcast_new_alert,
    broadcast_status_update,
)

KINDS = {
    'A': (
        'Metal Detector – Exit',
        'Maaf Pak, izin kami mau keluar. '
        'Mohon bantu buka pintu di area metal detector.'
    ),
    'B': (
        'Warehouse – Incoming',
        'Maaf Pak, izin ada barang masuk di area warehouse.'
    ),
    'C': (
        'Warehouse – Outgoing',
        'Maaf Pak, izin ada barang keluar di area warehouse.'
    ),
    'D': (
        'Security Assistance',
        'Mohon bantuan Security.'
    ),
}


def lock_request_kind(kind):
    """Serialize duplicate checks for the same request kind on PostgreSQL."""
    if connection.vendor != 'postgresql':
        return

    with connection.cursor() as cursor:
        cursor.execute(
            'SELECT pg_advisory_xact_lock(hashtext(%s))',
            [f'sas-request-kind:{kind}']
        )


def request_page(request):
    msg = ''
    success = False

    code = os.getenv('REQUEST_CODE', '')

    access_signature = salted_hmac(
        'sas-access', code
    ).hexdigest()

    activated = bool(code) and secrets.compare_digest(
        request.session.get('sas_access', ''),
        access_signature
    )

    if request.method == 'POST':

        form_action = request.POST.get('form_action', '')

        # First-time activation
        if form_action == 'activate':

            entered_code = request.POST.get('code', '')

            if code and secrets.compare_digest(
                code.encode('utf-8'),
                entered_code.encode('utf-8')
            ):
                request.session.cycle_key()
                request.session['sas_access'] = access_signature
                request.session.set_expiry(60 * 60 * 24 * 30)

                return redirect(request.path)

            msg = 'Kode akses salah. Silakan coba kembali.'

        # Send security request
        elif form_action == 'send':

            kind = request.POST.get('kind', '')

            if not activated:
                msg = 'Silakan aktivasi akses terlebih dahulu.'

            elif kind not in KINDS:
                msg = 'Jenis request tidak valid.'

            else:
                with transaction.atomic():

                    lock_request_kind(kind)

                    duplicate = Alert.objects.filter(
                        kind=kind,
                        created__gte=timezone.now() -
                        timedelta(seconds=30)
                    ).exists()

                    if duplicate:
                        msg = (
                            'Request serupa baru dikirim. '
                            'Mohon tunggu Security.'
                        )

                    else:
                        alert = Alert.objects.create(kind=kind)

                        transaction.on_commit(
                            lambda: broadcast_new_alert(
                                alert,
                                KINDS[kind][0],
                                KINDS[kind][1]
                            )
                        )

                        request.session['sas_message'] = (
                            f'Request #{alert.pk} berhasil dikirim. '
                            'Mohon tunggu Security.'
                        )

                        return redirect(request.path)

    if not msg:
        msg = request.session.pop('sas_message', '')
        success = bool(msg)

    return render(request, 'request.html', {
        'kinds': KINDS,
        'msg': msg,
        'success': success,
        'activated': activated,
    })


@staff_member_required
def security(request):
    return render(request, 'security.html')


@staff_member_required
def queue(request):

    alerts = Alert.objects.exclude(
        status='Completed'
    ).order_by('created')[:100]

    return JsonResponse({
        'alerts': [
            {
                'id': a.pk,
                'name': KINDS[a.kind][0],
                'voice': KINDS[a.kind][1],
                'status': a.status,
                'time': timezone.localtime(
                    a.created
                ).strftime('%H:%M:%S')
            }
            for a in alerts
            if a.kind in KINDS
        ]
    })



@staff_member_required
@require_POST
def action(request):

    now = timezone.now()
    act = request.POST.get('action')
    pk = request.POST.get('id', '')

    if not pk.isdigit():
        return JsonResponse({'ok': False}, status=400)

    q = Alert.objects.filter(pk=pk)

    if act == 'ack':
        n = q.filter(status='Waiting').update(
            status='Acknowledged',
            acknowledged=now
        )

    elif act == 'complete':
        n = q.filter(status='Acknowledged').update(
            status='Completed',
            completed=now
        )

    else:
        n = 0

    # SAS V2.0 - Broadcast status update
    if n:
        new_status = (
            'Acknowledged'
            if act == 'ack'
            else 'Completed'
        )

        transaction.on_commit(
            lambda: broadcast_status_update(
                int(pk),
                new_status
            )
        )

    return JsonResponse({'ok': bool(n)})
