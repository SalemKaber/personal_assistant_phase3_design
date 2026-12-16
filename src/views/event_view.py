from datetime import datetime, timedelta

from ..controllers.event_controller import EventController
from ..models.event import Event
from .base_view import ScreenView


class EventView(ScreenView):
    """Personal and social events with optional in-app reminders (UC-08)."""

    menu_title = "Events"

    def __init__(self, event_controller: EventController):
        self._event_controller = event_controller

    def format_event(self, event: Event) -> str:
        text = f"{event.starts_at:%Y-%m-%d %H:%M} {event.title}"
        return f"{text} - {event.description}" if event.description else text

    def render(self, data: list[Event]) -> str:
        return self.section("Events", (self.format_event(e) for e in data), "No events yet.")

    def run(self, user_id: str) -> None:
        self._user_id = user_id
        self.run_menu(self.menu_title, [
            ("View events", self._list), ("Add event", self._add), ("Edit event", self._edit),
            ("Delete event", self._delete)])

    def _events(self) -> list[Event]:
        return self._event_controller.list_events(self._user_id)

    def _list(self) -> None:
        self.show(self.render(self._events()))

    def _details(self, event: Event | None = None):
        title = self.ask("Title", event.title if event else None)
        day = self.ask_date("Date", event.event_date if event else None)
        at = self.ask_time("Time", event.event_time if event else None)
        description = self.ask("Description (optional)",
                               event.description if event else None, optional=True)
        minutes = self.ask_number("Remind me how many minutes before? (empty = no reminder)",
                                  whole=True, optional=True)
        remind_at = None if minutes is None else datetime.combine(day, at) - timedelta(minutes=minutes)
        return title, day, at, description or "", remind_at

    def _add(self) -> None:
        event = self._event_controller.create_event(self._user_id, *self._details())
        self.show(f"Event added: {self.format_event(event)}")

    def _edit(self) -> None:
        event = self.pick("Which event?", self._events(), self.format_event)
        if event is not None:
            self._event_controller.update_event(self._user_id, event.event_id,
                                                *self._details(event))
            self.show("Event updated.")

    def _delete(self) -> None:
        event = self.pick("Which event?", self._events(), self.format_event)
        if event and self.confirm(f"Delete '{event.title}'?"):
            self._event_controller.delete_event(self._user_id, event.event_id)
            self.show("Event deleted.")
