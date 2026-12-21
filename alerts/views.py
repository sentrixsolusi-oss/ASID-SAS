import os
import secrets

from django.contrib.admin.views.decorators import staff_member_required
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .constants import KINDS
from .models import Alert
from .services import create_alert


def request_page(request):
    msg = ""
    success = False
    code = os.getenv("REQUEST_CODE", "")
    access_signature = salted_hmac("sas-access", code).hexdigest()
    activated = bool(code) and secrets.compare_digest(
        request.session.get("sas_access", ""),
        access_signature,
    )

    if request.method == "POST":
        form_action = request.POST.get("form_action", "")
        if form_action == "activate":
            entered_code = request.POST.get("code", "")
            if code and secrets.compare_digest(code.encode("utf-8"), entered_code.encode("utf-8")):
                request.session.cycle_key()
                request.session["sas_access"] = access_signature
                request.session.set_expiry(60 * 60 * 24 * 30)
                return redirect(request.path)
            msg = "Kode akses salah. Silakan coba kembali."
        elif form_action == "send":
            kind = request.POST.get("kind", "")
            if not activated:
                msg = "Silakan aktivasi akses terlebih dahulu."
            else:
                try:
                    alert = create_alert(kind=kind)
                except ValueError:
                    msg = "Jenis request tidak valid."
                else:
                    if alert is None:
                        msg = "Request serupa baru dikirim. Mohon tunggu Security."
                    else:
                        request.session["sas_message"] = (
                            f"Request #{alert.pk} berhasil dikirim. Mohon tunggu Security."
                        )
                        return redirect(request.path)

    if not msg:
        msg = request.session.pop("sas_message", "")
        success = bool(msg)
    return render(request, "request.html", {"kinds": KINDS, "msg": msg, "success": success, "activated": activated})


@staff_member_required
def security(request):
    return render(request, "security.html")


@staff_member_required
def queue(request):
    alerts = Alert.objects.exclude(status="Completed").order_by("created")[:100]
    return JsonResponse({"alerts": [{"id": alert.pk, "name": KINDS[alert.kind][0], "voice": KINDS[alert.kind][1], "status": alert.status, "time": timezone.localtime(alert.created).strftime("%H:%M:%S")} for alert in alerts if alert.kind in KINDS]})


@staff_member_required
@require_POST
def action(request):
    now = timezone.now()
    action_name = request.POST.get("action")
    alert_id = request.POST.get("id", "")
    if not alert_id.isdigit():
        return JsonResponse({"ok": False}, status=400)
    alerts = Alert.objects.filter(pk=alert_id)
    if action_name == "ack":
        updated = alerts.filter(status="Waiting").update(status="Acknowledged", acknowledged=now)
    elif action_name == "complete":
        updated = alerts.filter(status="Acknowledged").update(status="Completed", completed=now)
    else:
        updated = 0
    return JsonResponse({"ok": bool(updated)})


@csrf_exempt
@require_POST
def internal_alert(request):
    expected_token = settings.INTERNAL_ALERT_TOKEN
    scheme, _, supplied_token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not expected_token or not secrets.compare_digest(supplied_token, expected_token):
        return JsonResponse({"detail": "Unauthorized."}, status=401)

    try:
        alert = create_alert(kind=request.POST.get("kind", ""))
    except ValueError:
        return JsonResponse({"detail": "Invalid alert kind."}, status=400)
    if alert is None:
        return JsonResponse({"detail": "A matching request was recently sent."}, status=409)
    return JsonResponse({"id": alert.pk, "status": alert.status}, status=201)
