from dataclasses import dataclass, field
from datetime import date

from ..models.budget_status import BudgetStatus
from ..models.category import Category
from ..models.expense import Expense
from ..repositories.interfaces import CategoryRepository, ExpenseRepository
from .budget_calculation_service import BudgetCalculationService
from .ownership import get_owned


@dataclass
class ExpenseResult:
    """The saved expense and the recalculated budgets it counts toward (UC-10 step 6)."""
    expense: Expense
    budgets: list[BudgetStatus] = field(default_factory=list)


class ExpenseService:
    """UC-10: record, edit and delete expenses, then run UC-11 (FR-09, FR-10)."""

    def __init__(self, expenses: ExpenseRepository, categories: CategoryRepository,
                 budget_calculation: BudgetCalculationService):
        self._expenses = expenses
        self._categories = categories
        self._budget_calculation = budget_calculation

    def list_expenses(self, user_id: str) -> list[Expense]:
        """UC-10 A1: newest first."""
        return sorted(self._expenses.list_by_user(user_id), key=lambda e: e.date, reverse=True)

    def add_expense(self, user_id: str, amount: float, day: date, category_id: int,
                    description: str | None = None) -> ExpenseResult:
        """UC-10 steps 2-6."""
        self._check_category(category_id)
        expense = Expense(self._expenses.next_id(), user_id, amount, day, category_id,
                          description)
        self._expenses.save(expense)
        return ExpenseResult(expense, self._budget_calculation.recalculate_for_expense(expense))

    def edit_expense(self, user_id: str, expense_id: int, amount: float, day: date,
                     category_id: int, description: str | None = None) -> ExpenseResult | None:
        """UC-10 A1. Budgets of the old and the new values are both recalculated, because a
        new date or category can move the expense to another budget."""
        old = get_owned(self._expenses, user_id, expense_id)
        if old is None:
            return None
        self._check_category(category_id)
        new = Expense(expense_id, user_id, amount, day, category_id, description)
        self._expenses.save(new)
        statuses = {s.budget_id: s for s in self._budget_calculation.recalculate_for_expense(old)}
        statuses.update((s.budget_id, s)
                        for s in self._budget_calculation.recalculate_for_expense(new))
        return ExpenseResult(new, list(statuses.values()))

    def delete_expense(self, user_id: str, expense_id: int) -> bool:
        """UC-10 A2, then UC-11 for the budgets it counted toward."""
        expense = get_owned(self._expenses, user_id, expense_id)
        if expense is None:
            return False
        self._expenses.delete(expense_id)
        self._budget_calculation.recalculate_for_expense(expense)
        return True

    def list_categories(self) -> list[Category]:
        return self._categories.list_all()

    def add_category(self, name: str) -> Category:
        """Reuses an existing category with the same name (ignoring case)."""
        existing = next((c for c in self._categories.list_all()
                         if c.name.lower() == (name or "").strip().lower()), None)
        if existing is not None:
            return existing
        category = Category(self._categories.next_id(), name)
        self._categories.save(category)
        return category

    def _check_category(self, category_id: int) -> None:
        if category_id is None or self._categories.get_by_id(category_id) is None:
            raise ValueError("Please choose an existing category.")
