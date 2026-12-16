from dataclasses import dataclass, field

from .appointment import Appointment
from .budget_status import BudgetStatus
from .event import Event
from .financial_summary import FinancialSummary
from .personal_goal import PersonalGoal
from .task import Task


@dataclass(frozen=True)
class Dashboard:
    """The overview shown after login (FR-11, UC-12). One per user (Phase 2: User 1-1 Dashboard).

    A read-only snapshot built by DashboardService each time it is opened, so it is
    never stored. The Phase 2 operations (getUpcomingAppointments, getPendingTasks, ...)
    became DashboardService methods; their results are the fields below.
    """
    user_id: str
    upcoming_appointments: list[Appointment] = field(default_factory=list)
    upcoming_events: list[Event] = field(default_factory=list)
    pending_tasks: list[Task] = field(default_factory=list)
    active_goals: list[PersonalGoal] = field(default_factory=list)
    financial_summary: FinancialSummary | None = None
    budget_statuses: list[BudgetStatus] = field(default_factory=list)
