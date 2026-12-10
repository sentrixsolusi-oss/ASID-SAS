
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
