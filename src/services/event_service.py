from datetime import date, datetime, time

from ..models.event import Event
from ..repositories.interfaces import EventRepository
from .notification_service import NotificationService
from .ownership import get_owned


class EventService:
    """UC-08: events and their in-app reminders (FR-07)."""

    def __init__(self, events: EventRepository, notification_service: NotificationService):
        self._events = events
        self._notification_service = notification_service

    def list_events(self, user_id: str) -> list[Event]:
        """UC-08 step 2: in date order."""
        return sorted(self._events.list_by_user(user_id), key=lambda e: e.starts_at)

    def create_event(self, user_id: str, title: str, event_date: date, event_time: time,
                     description: str = "", remind_at: datetime | None = None) -> Event:
        """UC-08 steps 4-9. The reminder is scheduled only if notifications are on (A3)."""
        event = Event(self._events.next_id(), user_id, title, event_date, event_time,
                      description)
        self._check_reminder(event, remind_at)
        self._events.save(event)
        if remind_at is not None:
            self._notification_service.schedule_reminder(event, remind_at)
        return event

    def update_event(self, user_id: str, event_id: int, title: str, event_date: date,
                     event_time: time, description: str = "",
                     remind_at: datetime | None = None) -> bool:
        """UC-08 A1. Old reminders are cancelled; a new one is set if remind_at is given."""
        if get_owned(self._events, user_id, event_id) is None:
            return False
        event = Event(event_id, user_id, title, event_date, event_time, description)
        self._check_reminder(event, remind_at)
        self._events.save(event)
        self._notification_service.cancel_reminders(user_id, event_id)
        if remind_at is not None:
            self._notification_service.schedule_reminder(event, remind_at)
        return True

    def delete_event(self, user_id: str, event_id: int) -> bool:
        """UC-08 A2. Pending reminders are cancelled too."""
        if get_owned(self._events, user_id, event_id) is None:
            return False
        self._events.delete(event_id)
        self._notification_service.cancel_reminders(user_id, event_id)
        return True

    @staticmethod
    def _check_reminder(event: Event, remind_at: datetime | None) -> None:
        if remind_at is not None and remind_at > event.starts_at:
            raise ValueError("The reminder must be before the event starts.")
