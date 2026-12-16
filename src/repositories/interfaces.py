"""Repository interfaces (data access abstraction, DIP).

Services depend only on these Protocols, never on a storage technology. Any class
that has the listed methods satisfies a Protocol (structural typing), so an in-memory,
JSON, CSV or SQLite repository can be swapped in without changing a service.

IDs: users, appointments, tasks, goals and progress updates use string IDs created by
the service (e.g. uuid4().hex). Events, notifications, budgets, expenses and categories
use integer IDs from next_id() (SequentialRepository), as in the Phase 2 class diagram.
"""
from __future__ import annotations

from datetime import date
from typing import Protocol, TypeVar

from ..models.user import User
from ..models.appointment import Appointment
from ..models.task import Task
from ..models.personal_goal import PersonalGoal
from ..models.progress_update import ProgressUpdate
from ..models.event import Event
from ..models.notification import Notification
from ..models.budget import Budget
from ..models.expense import Expense
from ..models.category import Category

T = TypeVar("T")


class Repository(Protocol[T]):
    def get_by_id(self, entity_id: str | int) -> T | None: ...
    def save(self, entity: T) -> None:
        """Insert or replace (same ID = same record)."""
    def delete(self, entity_id: str | int) -> None:
        """Deleting a missing ID does nothing."""


class UserScopedRepository(Repository[T], Protocol[T]):
    def list_by_user(self, user_id: str) -> list[T]:
        """Only the records owned by user_id (NFR-03)."""


class SequentialRepository(Protocol):
    """Repositories with integer IDs generate them."""
    def next_id(self) -> int:
        """A new ID that no saved record uses and that is not returned twice."""


class UserRepository(Repository[User], Protocol):
    def get_by_email(self, normalized_email: str) -> User | None:
        """Pass User.normalize_email(email): emails are unique ignoring case (FR-01)."""


class AppointmentRepository(UserScopedRepository[Appointment], Protocol):
    def find_overlaps(self, user_id: str, appointment: Appointment,
                      exclude_id: str | None = None) -> list[Appointment]:
        """The user's appointments that overlap (Appointment.overlaps), except
        exclude_id: the appointment being edited (FR-04, AT-04-03)."""


class TaskRepository(UserScopedRepository[Task], Protocol):
    pass


class GoalRepository(UserScopedRepository[PersonalGoal], Protocol):
    pass


class ProgressUpdateRepository(Repository[ProgressUpdate], Protocol):
    def list_by_goal(self, goal_id: str) -> list[ProgressUpdate]:
        """Oldest first."""
    def delete_by_goal(self, goal_id: str) -> None:
        """Composition: a goal's updates are deleted with the goal (Phase 2, 11.2)."""


class EventRepository(UserScopedRepository[Event], SequentialRepository, Protocol):
    pass


class NotificationRepository(UserScopedRepository[Notification], SequentialRepository, Protocol):
    pass


class BudgetRepository(UserScopedRepository[Budget], SequentialRepository, Protocol):
    pass


class ExpenseRepository(UserScopedRepository[Expense], SequentialRepository, Protocol):
    def list_for_period(self, user_id: str, start_date: date, end_date: date,
                        category_id: int | None = None) -> list[Expense]:
        """The user's expenses with start_date <= date <= end_date, and only that
        category when category_id is given (FR-10)."""


class CategoryRepository(Repository[Category], SequentialRepository, Protocol):
    def list_all(self) -> list[Category]: ...
