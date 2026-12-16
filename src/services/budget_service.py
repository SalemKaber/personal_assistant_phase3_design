from datetime import date

from ..models.budget import Budget
from ..repositories.interfaces import BudgetRepository
from .budget_calculation_service import BudgetCalculationService, BudgetStatus
from .ownership import get_owned


class BudgetService:
    """UC-09: create, view, edit and delete budgets (FR-08).

    After every create or edit it runs UC-11 («include») through
    BudgetCalculationService, so the remaining budget and any alert are up to date.
    Invalid input raises ValueError with the reason (from Budget).
    """

    def __init__(self, budget_repository: BudgetRepository,
                 budget_calculation: BudgetCalculationService):
        self._budgets = budget_repository
        self._calculation = budget_calculation

    def create_budget(self, user_id: str, amount: float, threshold_percent: int,
                      period_start: date | None = None, period_end: date | None = None,
                      category_id: int | None = None) -> BudgetStatus:
        budget = Budget(self._budgets.next_id(), user_id, amount, threshold_percent,
                        period_start, period_end, category_id)
        self._budgets.save(budget)
        return self._calculation.calculate_budget(user_id, budget.budget_id)

    def get_budget(self, user_id: str, budget_id: int) -> Budget | None:
        return get_owned(self._budgets, user_id, budget_id)

    def get_user_budgets(self, user_id: str) -> list[Budget]:
        return self._budgets.list_by_user(user_id)

    def get_status(self, user_id: str, budget_id: int) -> BudgetStatus | None:
        """Total spent, remaining amount and alert level for one budget."""
        return self._calculation.calculate_budget(user_id, budget_id)

    def edit_budget(self, user_id: str, budget_id: int, amount: float, threshold_percent: int,
                    period_start: date | None = None, period_end: date | None = None,
                    category_id: int | None = None) -> BudgetStatus | None:
        """None if the budget is not the user's. On ValueError nothing is changed."""
        budget = self.get_budget(user_id, budget_id)
        if budget is None:
            return None
        budget.edit(amount, threshold_percent, period_start, period_end, category_id)
        self._budgets.save(budget)
        return self._calculation.calculate_budget(user_id, budget_id)

    def delete_budget(self, user_id: str, budget_id: int) -> bool:
        """Expenses are kept (aggregation, Phase 2 conflict 6)."""
        if self.get_budget(user_id, budget_id) is None:
            return False
        self._budgets.delete(budget_id)
        return True
