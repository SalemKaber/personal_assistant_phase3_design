from datetime import date

from ..models.alert_type import AlertType
from ..models.budget import Budget
from ..models.budget_calculator import BudgetCalculator
from ..models.budget_status import BudgetStatus
from ..models.expense import Expense
from ..repositories.interfaces import BudgetRepository, ExpenseRepository
from .notification_service import NotificationService
from .ownership import get_owned


class BudgetCalculationService:
    """UC-11: totals, remaining budget and alerts."""

    def __init__(self, budget_repository: BudgetRepository,
                 expense_repository: ExpenseRepository,
                 calculator: BudgetCalculator,
                 notification_service: NotificationService):
        self._budgets = budget_repository
        self._expenses = expense_repository
        self._calculator = calculator
        self._notifications = notification_service

    def calculate_budget(self, user_id: str, budget_id: int) -> BudgetStatus | None:
        budget = get_owned(self._budgets, user_id, budget_id)
        if budget is None:
            return None
        return self._status(budget)

    def recalculate_for_expense(self, expense: Expense) -> list[BudgetStatus]:
        """Call after add/delete; for an edit, call for the old and new expense."""
        return [self._status(b) for b in self._budgets.list_by_user(expense.user_id)
                if b.covers(expense)]

    def _status(self, budget: Budget) -> BudgetStatus:
        expenses = self._expenses.list_for_period(
            budget.user_id, budget.period_start or date.min,
            budget.period_end or date.max, budget.category_id)
        total = self._calculator.calculate_total(expenses)
        alert = self._calculator.check_alert(budget, expenses)
        return BudgetStatus(
            budget.budget_id, total,
            self._calculator.calculate_remaining(budget, expenses), alert,
            self._notifications.create_budget_alert(budget, alert, total))
