from abc import abstractmethod
from datetime import datetime

from .owned_entity import OwnedEntity


class Notification(OwnedEntity):
    """Base class for in-app notifications (A-14, C-05).

    The application only creates concrete kinds of notification (EventReminder,
    BudgetAlert), so this class is abstract. Each subclass decides how it is shown
    by overriding display_text().
    """

    def __init__(self, notification_id: int, user_id: str, message: str,
                 is_enabled: bool, notification_date: datetime, created_at: datetime,
                 is_read: bool = False):
        if not message or not message.strip():
            raise ValueError("A notification needs a message.")
        super().__init__(user_id)
        self._notification_id = notification_id
        self._message = message
        self._is_enabled = is_enabled
        self._notification_date = notification_date
        self._created_at = created_at
        self._is_read = is_read

    # Read-only data: set once when the notification is created.
    @property
    def notification_id(self) -> int:
        return self._notification_id

    @property
    def entity_id(self) -> int:
        return self._notification_id

    @property
    def message(self) -> str:
        return self._message

    @property
    def notification_date(self) -> datetime:
        return self._notification_date

    @property
    def created_at(self) -> datetime:
        return self._created_at

    # State that changes only through the methods below.
    @property
    def is_enabled(self) -> bool:
        return self._is_enabled

    @property
    def is_read(self) -> bool:
        return self._is_read

    def enable(self) -> None:
        self._is_enabled = True

    def disable(self) -> None:
        self._is_enabled = False

    def mark_read(self) -> None:
        self._is_read = True

    def is_due(self, now: datetime) -> bool:
        """True when the notification should be shown to the user now."""
        return self._is_enabled and not self._is_read and self._notification_date <= now

    @abstractmethod
    def display_text(self) -> str:
        """The text shown to the user in the application."""

    def __repr__(self) -> str:
        return (f"{type(self).__name__}(id={self._notification_id}, "
                f"user={self.user_id!r}, message={self._message!r})")
