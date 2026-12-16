import datetime as dt

from .owned_entity import OwnedEntity


class Appointment(OwnedEntity):
    """A user's appointment (FR-03). Starts and ends on the same date (A-16).

    An Appointment object is always valid: the title is not empty and the end time is
    later than the start time. Invalid data raises ValueError before anything is saved.
    """

    def __init__(self, appointment_id: str, user_id: str, title: str,
                 date: dt.date, start_time: dt.time, end_time: dt.time, notes: str = ""):
        super().__init__(user_id)
        self._appointment_id = appointment_id
        self.title = title                              # validated by the setter
        self.notes = notes
        self.reschedule(date, start_time, end_time)     # validates the time range

    # ---- Identity and owner: read-only ----
    @property
    def appointment_id(self) -> str:
        return self._appointment_id

    @property
    def entity_id(self) -> str:
        return self._appointment_id

    # ---- Editable details ----
    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Title is required.")
        self._title = value.strip()

    @property
    def notes(self) -> str:
        return self._notes

    @notes.setter
    def notes(self, value: str | None) -> None:
        self._notes = value or ""

    # ---- Date and time: changed together so the range is always checked as a whole ----
    @property
    def date(self) -> dt.date:
        return self._date

    @property
    def start_time(self) -> dt.time:
        return self._start_time

    @property
    def end_time(self) -> dt.time:
        return self._end_time

    def reschedule(self, date: dt.date, start_time: dt.time, end_time: dt.time) -> None:
        if date is None or start_time is None or end_time is None:
            raise ValueError("Date, start time and end time are required.")
        if end_time <= start_time:
            raise ValueError("End time must be later than start time.")
        self._date, self._start_time, self._end_time = date, start_time, end_time

    def validate_time_range(self) -> bool:
        return self._end_time > self._start_time

    # ---- FR-04 (checkOverlap in the Phase 2 class diagram) ----
    def overlaps(self, other: "Appointment") -> bool:
        """True when both belong to the same user, are on the same date and each one
        starts before the other ends. Back-to-back (10:00-11:00, 11:00-12:00) is not a
        conflict, and an appointment never conflicts with itself (AT-04-01, AT-04-03)."""
        if other.appointment_id == self._appointment_id or not other.is_owned_by(self.user_id):
            return False
        return (self._date == other.date
                and self._start_time < other.end_time
                and other.start_time < self._end_time)

    def __repr__(self) -> str:
        return (f"Appointment(id={self._appointment_id!r}, title={self._title!r}, "
                f"{self._date} {self._start_time:%H:%M}-{self._end_time:%H:%M})")
