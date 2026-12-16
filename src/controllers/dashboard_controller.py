from datetime import date

from ..models.dashboard import Dashboard
from ..models.financial_summary import FinancialSummary
from ..models.personal_goal import PersonalGoal
from ..services.dashboard_service import DashboardService


class DashboardController:
    """Receives the dashboard's requests and passes them to DashboardService."""

    def __init__(self, service: DashboardService):
        self._service = service

    def get_dashboard(self, user_id: str, today: date | None = None) -> Dashboard:
        return self._service.get_dashboard(user_id, today)

    def filter_goals(self, user_id: str, status: str | None = None, start: date | None = None,
                     end: date | None = None) -> list[PersonalGoal]:
        return self._service.filter_goals(user_id, status, start, end)

    def financial_summary(self, user_id: str, start: date | None = None,
                          end: date | None = None, category_id: int | None = None,
                          budget_id: int | None = None,
                          today: date | None = None) -> FinancialSummary:
        return self._service.financial_summary(user_id, start, end, category_id, budget_id,
                                               today)

    def week_range(self, day: date) -> tuple[date, date]:
        return self._service.week_range(day)

    def month_range(self, day: date) -> tuple[date, date]:
        return self._service.month_range(day)
