import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User

from .models import Appointment, Message
from .utils import (
    MAX_CHAT_MESSAGE_LENGTH,
    authorize_appointment_participant,
    get_appointment_chat_group_name,
    serialize_chat_message,
)


class AppointmentChatConsumer(AsyncWebsocketConsumer):
    """Real-time, MySQL-persisted chat scoped to a single appointment and authorized roles."""

    async def connect(self):
        self.group_name = None
        self.appointment_id = None

        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return

        try:
            self.appointment_id = int(self.scope["url_route"]["kwargs"]["appointment_id"])
        except (KeyError, TypeError, ValueError):
            await self.close(code=4404)
            return

        status = await self._check_access(user.pk, self.appointment_id)
        if status == "not_found":
            await self.close(code=4404)
            return
        if status == "unauthorized":
            await self.close(code=4401)
            return
        if status != "ok":
            await self.close(code=4403)
            return

        self.group_name = get_appointment_chat_group_name(self.appointment_id)
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if self.group_name:
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data or not self.group_name or self.appointment_id is None:
            return

        try:
            data = json.loads(text_data)
        except (TypeError, json.JSONDecodeError):
            await self.send(text_data=json.dumps({"type": "error", "error": "Invalid JSON payload."}))
            return

        if not isinstance(data, dict):
            await self.send(text_data=json.dumps({"type": "error", "error": "Invalid message payload."}))
            return

        raw_content = data.get("content")
        if not isinstance(raw_content, str):
            await self.send(text_data=json.dumps({"type": "error", "error": "Message cannot be empty."}))
            return

        content = raw_content.strip()
        if not content:
            await self.send(text_data=json.dumps({"type": "error", "error": "Message cannot be empty."}))
            return
        if len(content) > MAX_CHAT_MESSAGE_LENGTH:
            await self.send(
                text_data=json.dumps(
                    {
                        "type": "error",
                        "error": f"Message is too long (maximum {MAX_CHAT_MESSAGE_LENGTH} characters).",
                    }
                )
            )
            return

        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return

        result = await self._persist_message(user.pk, self.appointment_id, content)
        if result["status"] != "ok":
            await self.send(text_data=json.dumps({"type": "error", "error": result["error"]}))
            if result["status"] in ("unauthorized", "forbidden", "not_found"):
                await self.close(code=result["close_code"])
            return

        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "chat_message",
                "message": result["payload"],
            },
        )

    async def chat_message(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "chat_message",
                    "message": event["message"],
                }
            )
        )

    @database_sync_to_async
    def _check_access(self, user_id, appointment_id):
        user = User.objects.filter(pk=user_id, is_active=True).first()
        if not user:
            return "unauthorized"
        appointment = (
            Appointment.objects.select_related("doctor__user", "patient__user")
            .filter(pk=appointment_id)
            .first()
        )
        if not appointment:
            return "not_found"
        allowed, _, _, _, _ = authorize_appointment_participant(user, appointment)
        return "ok" if allowed else "forbidden"

    @database_sync_to_async
    def _persist_message(self, user_id, appointment_id, content):
        user = User.objects.filter(pk=user_id, is_active=True).first()
        if not user:
            return {"status": "unauthorized", "error": "Authentication required.", "close_code": 4401}

        appointment = (
            Appointment.objects.select_related("doctor__user", "patient__user")
            .filter(pk=appointment_id)
            .first()
        )
        if not appointment:
            return {"status": "not_found", "error": "Appointment not found.", "close_code": 4404}

        allowed, _, receiver, _, _ = authorize_appointment_participant(user, appointment)
        if not allowed or receiver is None:
            return {
                "status": "forbidden",
                "error": "You are not authorized to send messages in this consultation.",
                "close_code": 4403,
            }

        msg = Message.objects.create(
            sender=user,
            receiver=receiver,
            appointment=appointment,
            content=content,
        )
        msg = Message.objects.select_related(
            "sender__doctor_profile",
            "sender__patient_profile",
            "receiver__doctor_profile",
            "receiver__patient_profile",
        ).get(pk=msg.pk)
        return {"status": "ok", "payload": serialize_chat_message(msg)}
