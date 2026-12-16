import datetime as dt

from .owned_entity import OwnedEntity


class PersonalGoal(OwnedEntity):
    """A personal goal with a target date and manual progress (FR-06, A-07)."""

    STATUSES = ("Active", "Completed")

    def __init__(self, goal_id: str, user_id: str, title: str, target_date: dt.date,
                 status: str = "Active"):
        super().__init__(user_id)
        self._goal_id = goal_id
        self.title = title
        self.target_date = target_date
        if status not in self.STATUSES:
            raise ValueError("Goal status must be Active or Completed.")
        self._status = status               # a new goal is Active (UC-07 step 7)

    @property
    def goal_id(self) -> str:
        return self._goal_id

    @property
    def entity_id(self) -> str:
        return self._goal_id

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Title is required.")
        self._title = value.strip()

    @property
    def target_date(self) -> dt.date:
        return self._target_date

    @target_date.setter
    def target_date(self, value: dt.date) -> None:
        if not isinstance(value, dt.date):
            raise ValueError("Target date is required.")
        self._target_date = value

    @property
    def status(self) -> str:
        """Read-only: changed only through complete() and reopen() (UC-07 A6, ST-03)."""
        return self._status

    @property
    def is_active(self) -> bool:
        return self._status == "Active"

    def complete(self) -> None:
        self._status = "Completed"

    def reopen(self) -> None:
        self._status = "Active"

    def __repr__(self) -> str:
        return f"PersonalGoal(id={self._goal_id!r}, title={self._title!r}, {self._status})"
