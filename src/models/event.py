import datetime as dt

from .owned_entity import OwnedEntity


class Event(OwnedEntity):
    """A personal or social event (FR-07). Reminders are EventReminder notifications."""

    def __init__(self, event_id: int, user_id: str, title: str, event_date: dt.date,
                 event_time: dt.time, description: str = ""):
        super().__init__(user_id)
        self._event_id = event_id
        self.title = title
        self.event_date = event_date
        self.event_time = event_time
        self.description = description

    @property
    def event_id(self) -> int:
        return self._event_id

    @property
    def entity_id(self) -> int:
        return self._event_id

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Title is required.")
        self._title = value.strip()

    @property
    def event_date(self) -> dt.date:
        return self._event_date

    @event_date.setter
    def event_date(self, value: dt.date) -> None:
        if not isinstance(value, dt.date):
            raise ValueError("A valid event date is required.")
        self._event_date = value

    @property
    def event_time(self) -> dt.time:
        return self._event_time

    @event_time.setter
    def event_time(self, value: dt.time) -> None:
        if not isinstance(value, dt.time):
            raise ValueError("A valid event time is required.")
        self._event_time = value

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str | None) -> None:
        self._description = value or ""

    @property
    def starts_at(self) -> dt.datetime:
        return dt.datetime.combine(self._event_date, self._event_time)

    def __repr__(self) -> str:
        return f"Event(id={self._event_id!r}, title={self._title!r}, {self.starts_at:%Y-%m-%d %H:%M})"
