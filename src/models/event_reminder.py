from datetime import datetime

from .notification import Notification


class EventReminder(Notification):
    """In-app reminder for an event (FR-07, UC-08)."""

    def __init__(self, notification_id: int, user_id: str, message: str,
                 is_enabled: bool, notification_date: datetime, created_at: datetime,
                 is_read: bool = False, *, event_id: int):
        super().__init__(notification_id, user_id, message, is_enabled,
                         notification_date, created_at, is_read)
        self._event_id = event_id

    @property
    def event_id(self) -> int:
        return self._event_id

    @property
    def reminder_date(self) -> datetime:
        """The time the reminder is shown; it is the notification date."""
        return self.notification_date

    def display_text(self) -> str:
        return f"Reminder ({self.reminder_date:%Y-%m-%d %H:%M}): {self.message}"
