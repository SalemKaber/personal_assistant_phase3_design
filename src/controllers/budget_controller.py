from datetime import date

from ..models.budget import Budget
from ..services.budget_calculation_service import BudgetStatus
from ..services.budget_service import BudgetService


class BudgetController:
    """Receives the budget screen's requests and passes them to BudgetService."""

    def __init__(self, service: BudgetService):
        self._service = service

    def create_budget(self, user_id: str, amount: float, threshold_percent: int,
                      period_start: date | None = None, period_end: date | None = None,
                      category_id: int | None = None) -> BudgetStatus:
        return self._service.create_budget(user_id, amount, threshold_percent,
                                           period_start, period_end, category_id)

    def get_budget(self, user_id: str, budget_id: int) -> Budget | None:
        return self._service.get_budget(user_id, budget_id)

    def get_user_budgets(self, user_id: str) -> list[Budget]:
        return self._service.get_user_budgets(user_id)

    def get_status(self, user_id: str, budget_id: int) -> BudgetStatus | None:
        return self._service.get_status(user_id, budget_id)

    def edit_budget(self, user_id: str, budget_id: int, amount: float, threshold_percent: int,
                    period_start: date | None = None, period_end: date | None = None,
                    category_id: int | None = None) -> BudgetStatus | None:
        return self._service.edit_budget(user_id, budget_id, amount, threshold_percent,
                                         period_start, period_end, category_id)

    def delete_budget(self, user_id: str, budget_id: int) -> bool:
        return self._service.delete_budget(user_id, budget_id)
