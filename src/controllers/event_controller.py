from datetime import date, datetime, time

from ..models.event import Event
from ..services.event_service import EventService


class EventController:
    """Receives the event screen's requests and passes them to EventService (no business logic)."""

    def __init__(self, service: EventService):
        self._service = service

    def list_events(self, user_id: str) -> list[Event]:
        return self._service.list_events(user_id)

    def create_event(self, user_id: str, title: str, event_date: date, event_time: time,
                     description: str = "", remind_at: datetime | None = None) -> Event:
        return self._service.create_event(user_id, title, event_date, event_time,
                                          description, remind_at)

    def update_event(self, user_id: str, event_id: int, title: str, event_date: date,
                     event_time: time, description: str = "",
                     remind_at: datetime | None = None) -> bool:
        return self._service.update_event(user_id, event_id, title, event_date, event_time,
                                          description, remind_at)

    def delete_event(self, user_id: str, event_id: int) -> bool:
        return self._service.delete_event(user_id, event_id)
