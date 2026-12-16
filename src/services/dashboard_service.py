import calendar
from datetime import date, timedelta

from ..models.budget import Budget
from ..models.dashboard import Dashboard
from ..models.financial_summary import FinancialSummary
from ..models.personal_goal import PersonalGoal
from ..repositories.interfaces import (AppointmentRepository, BudgetRepository,
                                       CategoryRepository, EventRepository, ExpenseRepository,
                                       GoalRepository, TaskRepository)
from .budget_calculation_service import BudgetCalculationService
from .ownership import get_owned


class DashboardService:
    """UC-12 and UC-13: the dashboard and its filters (FR-11). Reads only the user's records."""

    def __init__(self, appointments: AppointmentRepository, tasks: TaskRepository,
                 events: EventRepository, goals: GoalRepository, budgets: BudgetRepository,
                 expenses: ExpenseRepository, categories: CategoryRepository,
                 budget_calculation: BudgetCalculationService):
        self._appointments = appointments
        self._tasks = tasks
        self._events = events
        self._goals = goals
        self._budgets = budgets
        self._expenses = expenses
        self._categories = categories
        self._budget_calculation = budget_calculation

    def get_dashboard(self, user_id: str, today: date | None = None) -> Dashboard:
        """UC-12: upcoming appointments and events, pending tasks, active goals, the
        current month's spending and every budget's status (runs UC-11, «include»)."""
        today = today or date.today()
        appointments = sorted((a for a in self._appointments.list_by_user(user_id)
                               if a.date >= today), key=lambda a: (a.date, a.start_time))
        events = sorted((e for e in self._events.list_by_user(user_id)
                         if e.event_date >= today), key=lambda e: e.starts_at)
        tasks = sorted((t for t in self._tasks.list_by_user(user_id) if t.is_pending),
                       key=lambda t: t.due_date)
        statuses = [self._budget_calculation.calculate_budget(user_id, b.budget_id)
                    for b in self._budgets.list_by_user(user_id)]
        return Dashboard(user_id, appointments, events, tasks,
                         self.filter_goals(user_id),
                         self.financial_summary(user_id, today=today), statuses)

    def filter_goals(self, user_id: str, status: str | None = None, start: date | None = None,
                     end: date | None = None) -> list[PersonalGoal]:
        """UC-13 goal filters. No status: Active goals (A1). ValueError if end < start (E1)."""
        status = status or "Active"
        if status not in PersonalGoal.STATUSES:
            raise ValueError("Goal status must be Active or Completed.")
        self._check_range(start, end)
        goals = [g for g in self._goals.list_by_user(user_id) if g.status == status
                 and (start is None or g.target_date >= start)
                 and (end is None or g.target_date <= end)]
        return sorted(goals, key=lambda g: g.target_date)

    def financial_summary(self, user_id: str, start: date | None = None, end: date | None = None,
                          category_id: int | None = None, budget_id: int | None = None,
                          today: date | None = None) -> FinancialSummary:
        """UC-13 financial filters: period, category and/or budget.

        No period: the current month (A2). ValueError if end < start (E1).
        Remaining comes from the chosen budget, or from the one budget that matches the
        category; with no matching budget it is None (UC-11 A3).
        """
        if start is None and end is None:
            start, end = self.month_range(today or date.today())
        elif start is None or end is None:
            raise ValueError("Choose both a start date and an end date.")
        self._check_range(start, end)

        budget = None
        if budget_id is not None:
            budget = get_owned(self._budgets, user_id, budget_id)
            if budget is None:
                raise ValueError("Budget not found.")
        expenses = self._expenses.list_for_period(user_id, start, end, category_id)
        if budget is not None:
            expenses = [e for e in expenses if budget.covers(e)]
        else:
            budget = self._matching_budget(user_id, category_id, start, end)

        remaining = None
        if budget is not None:
            remaining = self._budget_calculation.calculate_budget(user_id,
                                                                  budget.budget_id).remaining
        category = self._categories.get_by_id(category_id) if category_id is not None else None
        return FinancialSummary(f"{start} to {end}", category.name if category else None,
                                sum(e.amount for e in expenses), remaining)

    @staticmethod
    def month_range(day: date) -> tuple[date, date]:
        return day.replace(day=1), day.replace(day=calendar.monthrange(day.year, day.month)[1])

    @staticmethod
    def week_range(day: date) -> tuple[date, date]:
        monday = day - timedelta(days=day.weekday())
        return monday, monday + timedelta(days=6)

    def _matching_budget(self, user_id: str, category_id: int | None, start: date,
                         end: date) -> Budget | None:
        """The only budget for this category whose period overlaps the chosen period."""
        matches = [b for b in self._budgets.list_by_user(user_id)
                   if b.category_id == category_id
                   and (b.period_start is None or (b.period_start <= end and b.period_end >= start))]
        return matches[0] if len(matches) == 1 else None

    @staticmethod
    def _check_range(start: date | None, end: date | None) -> None:
        if start is not None and end is not None and end < start:
            raise ValueError("The end date cannot be before the start date.")
