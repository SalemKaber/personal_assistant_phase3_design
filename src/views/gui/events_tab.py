from datetime import datetime, timedelta

from ...controllers.event_controller import EventController
from .base_tab import BaseTab
from .dialogs import Field


class EventsTab(BaseTab):
    """UC-08: personal and social events with optional in-app reminders."""

    title = "Events"

    def __init__(self, master, user_id, dialogs, controller: EventController):
        super().__init__(master, user_id, dialogs)
        self._controller = controller
        self._table = self.make_table(self, [("date", "Date", 110), ("time", "Time", 70),
                                             ("title", "Event", 260),
                                             ("description", "Description", 300)])
        self.make_buttons(self, [("Add event", self.add), ("Edit", self.edit),
                                 ("Delete", self.delete)])

    @staticmethod
    def _fields():
        return [Field("title", "Title"), Field("event_date", "Date", "date"),
                Field("event_time", "Time", "time"),
                Field("description", "Description", optional=True),
                Field("remind_minutes", "Remind me (minutes before)", "int", optional=True)]

    @staticmethod
    def _arguments(values: dict) -> dict:
        minutes = values.pop("remind_minutes")
        values["description"] = values["description"] or ""
        values["remind_at"] = None if minutes is None else (
            datetime.combine(values["event_date"], values["event_time"]) - timedelta(minutes=minutes))
        return values

    def refresh(self) -> None:
        self.fill(self._table, self._controller.list_events(self.user_id),
                  lambda e: (e.event_date, e.event_time.strftime("%H:%M"), e.title, e.description))

    def add(self) -> None:
        if self.form_until_valid("Add event", self._fields(), None, lambda v:
                                 self._controller.create_event(self.user_id, **self._arguments(dict(v)))):
            self.refresh()

    def edit(self) -> None:
        event = self.selected(self._table, "an event")
        if event and self.form_until_valid(
                "Edit event", self._fields(),
                {"title": event.title, "event_date": event.event_date,
                 "event_time": event.event_time, "description": event.description},
                lambda v: self._controller.update_event(self.user_id, event.event_id,
                                                        **self._arguments(dict(v)))):
            self.refresh()

    def delete(self) -> None:
        event = self.selected(self._table, "an event")
        if event and self.dialogs.confirm(f"Delete the event '{event.title}'?"):
            self._controller.delete_event(self.user_id, event.event_id)
            self.refresh()
