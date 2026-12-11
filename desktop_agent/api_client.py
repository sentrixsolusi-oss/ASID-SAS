import requests

from config import (
    DEVICE_TOKEN,
    STATUS_API,
    QUEUE_API,
    ACTION_API,
    REQUEST_TIMEOUT
)


class APIClient:

    def __init__(self):

        self.headers = {
            "Authorization": f"Bearer {DEVICE_TOKEN}",
            "Accept": "application/json"
        }

    def check_status(self):

        response = requests.get(
            STATUS_API,
            headers=self.headers,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False
        )

        response.raise_for_status()

        return response.json()

    def get_queue(self):

        response = requests.get(
            QUEUE_API,
            headers=self.headers,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False
        )

        response.raise_for_status()

        return response.json()

    def send_action(self, alert_id, action):

        response = requests.post(
            ACTION_API,
            headers=self.headers,
            json={
                "id": alert_id,
                "action": action
            },
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False
        )

        response.raise_for_status()

        return response.json()

    def acknowledge(self, alert_id):

        return self.send_action(
            alert_id,
            "ack"
        )

    def complete(self, alert_id):

        return self.send_action(
            alert_id,
            "complete"
        )