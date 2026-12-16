import datetime as dt

from .owned_entity import OwnedEntity


class Task(OwnedEntity):
    """A task with a due date, priority and status (FR-05, A-05, A-06)."""

    PRIORITIES = ("High", "Medium", "Low")
    STATUSES = ("Pending", "In Progress", "Completed")

    def __init__(self, task_id: str, user_id: str, title: str, due_date: dt.date,
                 priority: str, status: str = "Pending"):
        super().__init__(user_id)
        self._task_id = task_id
        self.title = title
        self.due_date = due_date
        self.priority = priority
        self.update_status(status)          # a new task is Pending (UC-06 step 7)

    @property
    def task_id(self) -> str:
        return self._task_id

    @property
    def entity_id(self) -> str:
        return self._task_id

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Title is required.")
        self._title = value.strip()

    @property
    def due_date(self) -> dt.date:
        return self._due_date

    @due_date.setter
    def due_date(self, value: dt.date) -> None:
        if not isinstance(value, dt.date):
            raise ValueError("Due date is required.")
        self._due_date = value

    @property
    def priority(self) -> str:
        return self._priority

    @priority.setter
    def priority(self, value: str) -> None:
        if value not in self.PRIORITIES:
            raise ValueError("Priority must be High, Medium or Low.")
        self._priority = value

    @property
    def status(self) -> str:
        """Read-only: changed only through update_status()."""
        return self._status

    def update_status(self, status: str) -> None:
        """Any direction is allowed (UC-06 A4, ST-02)."""
        if status not in self.STATUSES:
            raise ValueError("Status must be Pending, In Progress or Completed.")
        self._status = status

    @property
    def is_pending(self) -> bool:
        """Not finished yet; shown on the dashboard (FR-11)."""
        return self._status != "Completed"

    def __repr__(self) -> str:
        return f"Task(id={self._task_id!r}, title={self._title!r}, {self._priority}, {self._status})"
