from collections.abc import Iterable

from .alert_type import AlertType
from .budget import Budget
from .expense import Expense


class BudgetCalculator:
    """Pure domain calculator for budget totals and alerts (UC-11, FR-10).

    It keeps no state: the 'no duplicate alert' rule (Phase 2 lastAlert) is handled
    per budget by BudgetAlert.dedup_key in NotificationService, because one shared
    lastAlert would mix the alerts of different budgets.
    """

    def calculate_total(self, expenses: Iterable[Expense]) -> float:
        return sum(expense.amount for expense in expenses)

    def calculate_remaining(self, budget: Budget, expenses: Iterable[Expense]) -> float:
        return budget.amount - self.calculate_total(expenses)

    def check_alert(self, budget: Budget, expenses: Iterable[Expense]) -> AlertType:
        total = self.calculate_total(expenses)
        # Exceeded replaces threshold reached (UC-11 A2): strictly more than the budget.
        if total > budget.amount:
            return AlertType.BUDGET_EXCEEDED
        if total >= budget.threshold_amount:       # UC-11 A1: reached means >=
            return AlertType.THRESHOLD_REACHED
        return AlertType.NONE
