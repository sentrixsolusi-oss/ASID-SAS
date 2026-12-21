from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Alert


@override_settings(ALLOWED_HOSTS=['testserver'])
class InternalAlertApiTests(TestCase):
    def test_authorized_request_creates_and_broadcasts_an_alert(self):
        with self.settings(INTERNAL_ALERT_TOKEN='test-token'):
            response = self.client.post(
                reverse('internal_alert'),
                {'kind': 'A'},
                HTTP_AUTHORIZATION='Bearer test-token',
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Alert.objects.get().kind, 'A')

    def test_request_without_token_is_rejected(self):
        with self.settings(INTERNAL_ALERT_TOKEN='test-token'):
            response = self.client.post(
                reverse('internal_alert'),
                {'kind': 'A'},
            )

        self.assertEqual(response.status_code, 401)
        self.assertFalse(Alert.objects.exists())
