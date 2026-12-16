from dataclasses import dataclass

from .alert_type import AlertType
from .notification import Notification


@dataclass(frozen=True)
class BudgetStatus:
    """Result of UC-11 for one budget: total spent, remaining amount and alert level."""
    budget_id: int
    total_spent: float
    remaining: float          # negative when the budget is exceeded
    alert: AlertType
    notification: Notification | None   # the alert created now, if any
