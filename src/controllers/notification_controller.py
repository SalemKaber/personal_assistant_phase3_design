from datetime import datetime

from ..models.notification import Notification
from ..services.notification_service import NotificationService


class NotificationController:
    """Receives the notification panel's requests and passes them to NotificationService."""

    def __init__(self, service: NotificationService):
        self._service = service

    def list_due(self, user_id: str, now: datetime | None = None) -> list[Notification]:
        return self._service.list_due(user_id, now)

    def mark_read(self, user_id: str, notification_id: int) -> bool:
        return self._service.mark_read(user_id, notification_id)
