"""Chat WebSocket consumer."""

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        if not self.user.is_authenticated:
            await self.close()
            return

        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        self.room_group_name = f'chat_{self.conversation_id}'

        # Verify user is in conversation
        if not await self.is_participant():
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        # Mark user as online
        await self.set_user_online(True)

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
        if hasattr(self, 'user') and self.user.is_authenticated:
            await self.set_user_online(False)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return

        msg_type = data.get('type', 'message')

        if msg_type == 'message':
            content = data.get('content', '').strip()
            if not content or len(content) > 4000:
                return

            message = await self.save_message(content)
            if message:
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'chat_message',
                        'message_id': message['id'],
                        'content': message['content'],
                        'sender': message['sender'],
                        'sender_display': message['sender_display'],
                        'sender_avatar': message['sender_avatar'],
                        'timestamp': message['timestamp'],
                        'is_read': False,
                    }
                )
        elif msg_type == 'typing':
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'typing_indicator',
                    'user': self.user.username,
                    'is_typing': data.get('is_typing', False),
                }
            )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message_id': event['message_id'],
            'content': event['content'],
            'sender': event['sender'],
            'sender_display': event['sender_display'],
            'sender_avatar': event['sender_avatar'],
            'timestamp': event['timestamp'],
            'is_read': event['is_read'],
            'is_own': event['sender'] == self.user.username,
        }))

    async def typing_indicator(self, event):
        if event['user'] != self.user.username:
            await self.send(text_data=json.dumps({
                'type': 'typing',
                'user': event['user'],
                'is_typing': event['is_typing'],
            }))

    @database_sync_to_async
    def is_participant(self):
        from .models import Conversation
        try:
            conv = Conversation.objects.get(pk=self.conversation_id)
            return conv.participants.filter(pk=self.user.pk).exists()
        except Conversation.DoesNotExist:
            return False

    @database_sync_to_async
    def save_message(self, content):
        from .models import Conversation, Message
        try:
            conv = Conversation.objects.get(pk=self.conversation_id)
            msg = Message.objects.create(
                conversation=conv,
                sender=self.user,
                content=content,
            )
            # Update conversation timestamp
            conv.save()  # triggers auto_now
            return {
                'id': msg.pk,
                'content': msg.content,
                'sender': self.user.username,
                'sender_display': self.user.get_display_name(),
                'sender_avatar': self.user.get_avatar_url(),
                'timestamp': msg.created_at.strftime('%H:%M'),
            }
        except Exception:
            return None

    @database_sync_to_async
    def set_user_online(self, is_online):
        from accounts.models import User
        User.objects.filter(pk=self.user.pk).update(
            is_online=is_online,
            last_seen=timezone.now()
        )
