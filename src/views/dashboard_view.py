from datetime import date

from ..controllers.dashboard_controller import DashboardController
from ..controllers.expense_controller import ExpenseController
from ..models.dashboard import Dashboard
from ..models.financial_summary import FinancialSummary
from ..models.personal_goal import PersonalGoal
from .base_view import ScreenView


class DashboardView(ScreenView):
    """The personal dashboard (UC-12) and its filters (UC-13)."""

    menu_title = "Dashboard"

    def __init__(self, dashboard_controller: DashboardController,
                 expense_controller: ExpenseController | None = None):
        self._dashboard_controller = dashboard_controller
        self._expense_controller = expense_controller

    @staticmethod
    def format_finances(summary: FinancialSummary | None) -> str:
        if summary is None:
            return "Finances\n  No financial data."
        category = f", category {summary.category}" if summary.category else ""
        text = f"Finances ({summary.period}{category})\n  Spent: {summary.total_expenses:.2f}"
        if summary.remaining_budget is not None:        # UC-11 A3: totals only otherwise
            text += f"  Remaining: {summary.remaining_budget:.2f}"
        return text

    def render(self, data: Dashboard) -> str:
        parts = [
            self.section("Upcoming appointments",
                         (f"{a.date} {a.start_time:%H:%M} {a.title}"
                          for a in data.upcoming_appointments), "No upcoming appointments."),
            self.section("Upcoming events",
                         (f"{e.starts_at:%Y-%m-%d %H:%M} {e.title}" for e in data.upcoming_events),
                         "No upcoming events."),
            self.section("Pending tasks",
                         (f"{t.title} (due {t.due_date}, {t.status})" for t in data.pending_tasks),
                         "No pending tasks."),
            self.section("Active goals",
                         (f"{g.title} (target {g.target_date})" for g in data.active_goals),
                         "No active goals."),
            self.format_finances(data.financial_summary),
            self.section("Budget status",
                         (f"Budget #{s.budget_id}: spent {s.total_spent:.2f}, "
                          f"remaining {s.remaining:.2f}" for s in data.budget_statuses),
                         "No budgets yet."),
        ]
        return "\n\n".join(parts)

    def render_goals(self, goals: list[PersonalGoal]) -> str:
        return self.section("Goal progress summary",
                            (f"{g.title} (target {g.target_date}, {g.status})" for g in goals),
                            "No goals match these filters.")

    def show_dashboard(self, user_id: str) -> None:
        self.show(f"\n=== Dashboard ===\n{self.render(self._dashboard_controller.get_dashboard(user_id))}")

    def run(self, user_id: str) -> None:
        self._user_id = user_id
        self.show_dashboard(user_id)
        self.run_menu(self.menu_title, [
            ("Refresh dashboard", lambda: self.show_dashboard(user_id)),
            ("Filter goal progress", self._filter_goals),
            ("Filter financial summary", self._filter_finances)])

    def _filter_goals(self) -> None:
        status = ["Active", "Completed"][self.choose("Goal status", ["Active", "Completed"])]
        start = self.ask_date("Target date from (optional)", optional=True)
        end = self.ask_date("Target date to (optional)", optional=True)
        self.show(self.render_goals(
            self._dashboard_controller.filter_goals(self._user_id, status, start, end)))

    def _filter_finances(self) -> None:
        period = self.choose("Time period", ["This week", "This month", "Custom date range"])
        if period == 0:
            start, end = self._dashboard_controller.week_range(date.today())
        elif period == 1:
            start, end = self._dashboard_controller.month_range(date.today())
        else:
            start, end = self.ask_date("From"), self.ask_date("To")
        category_id = None
        if self._expense_controller is not None and self.confirm("Filter by category?"):
            categories = self._expense_controller.list_categories()
            category_id = categories[self.choose("Category", [c.name for c in categories])].category_id
        budget_id = self.ask_number("Budget number (optional)", whole=True, optional=True)
        self.show(self.format_finances(self._dashboard_controller.financial_summary(
            self._user_id, start, end, category_id, budget_id)))
