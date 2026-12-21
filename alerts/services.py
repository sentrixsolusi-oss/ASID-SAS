from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .constants import KINDS
from .models import Alert


def create_alert(*, kind):
    if kind not in KINDS:
        raise ValueError("Invalid alert kind.")

    with transaction.atomic():
        duplicate = Alert.objects.filter(
            kind=kind,
            created__gte=timezone.now() - timedelta(seconds=30),
        ).exists()
        if duplicate:
            return None

        return Alert.objects.create(kind=kind)
