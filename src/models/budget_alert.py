from datetime import datetime

from .alert_type import AlertType
from .notification import Notification


class BudgetAlert(Notification):
    """In-app alert when spending reaches the threshold or exceeds a budget (FR-10, UC-11)."""

    def __init__(self, notification_id: int, user_id: str, message: str,
                 is_enabled: bool, notification_date: datetime, created_at: datetime,
                 is_read: bool = False, *, budget_id: int, alert_type: AlertType,
                 budget_amount: float, threshold_percent: int):
        if alert_type is AlertType.NONE:
            raise ValueError("A budget alert needs a threshold or exceeded level.")
        super().__init__(notification_id, user_id, message, is_enabled,
                         notification_date, created_at, is_read)
        self._budget_id = budget_id
        self._alert_type = alert_type
        self._budget_amount = budget_amount
        self._threshold_percent = threshold_percent

    @property
    def budget_id(self) -> int:
        return self._budget_id

    @property
    def alert_type(self) -> AlertType:
        return self._alert_type

    @property
    def budget_amount(self) -> float:
        return self._budget_amount

    @property
    def threshold_percent(self) -> int:
        return self._threshold_percent

    @property
    def dedup_key(self) -> str:
        """Same budget, same limit setting and same level -> same key (no duplicate alert)."""
        return (f"budget:{self._budget_id}:{self._budget_amount}:"
                f"{self._threshold_percent}:{self._alert_type.value}")

    def display_text(self) -> str:
        title = ("Budget exceeded" if self._alert_type is AlertType.BUDGET_EXCEEDED
                 else "Budget threshold reached")
        return f"{title}: {self.message}"
