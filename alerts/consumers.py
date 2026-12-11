
from channels.generic.websocket import AsyncJsonWebsocketConsumer


class SecurityAlertConsumer(AsyncJsonWebsocketConsumer):

    group_name = 'security_alerts'

    async def connect(self):

        user = self.scope.get('user')

        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return

        if not user.is_active or not user.is_staff:
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()

        await self.send_json({
            'event': 'connected',
            'message': 'SAS Real-Time Connected',
        })

    async def disconnect(self, close_code):

        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def receive_json(self, content):

        if content.get('event') == 'ping':
            await self.send_json({
                'event': 'pong'
            })

    async def security_alert(self, event):

        await self.send_json(
            event['payload']
        )

from .device_auth import is_valid_device_token


class DeviceAlertConsumer(AsyncJsonWebsocketConsumer):

    group_name = 'security_alerts'

    async def connect(self):

        self.joined_group = False

        headers = dict(self.scope.get('headers', []))

        authorization = headers.get(
            b'authorization',
            b''
        ).decode('utf-8', errors='ignore')

        scheme, _, token = authorization.partition(' ')

        if (
            scheme.lower() != 'bearer'
            or not is_valid_device_token(token)
        ):
            await self.close(code=4401)
            return

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        self.joined_group = True

        await self.accept()

        await self.send_json({
            'event': 'connected',
            'message': 'SAS Desktop Agent Connected'
        })

    async def disconnect(self, close_code):

        if self.joined_group:

            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )

    async def receive_json(self, content):

        if content.get('event') == 'ping':

            await self.send_json({
                'event': 'pong'
            })

    async def security_alert(self, event):

        await self.send_json(event['payload'])