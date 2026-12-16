"""In-memory repositories: working implementations of every Protocol in interfaces.py.

They let main.py and the tests run before persistence exists. Data is lost when the
program stops. File or database persistence (JSON/CSV/SQLite, Person 3) can subclass
these and save/load the data, or implement the Protocols directly.
"""
from __future__ import annotations

from datetime import date
from typing import Generic, TypeVar

from ..models.appointment import Appointment
from ..models.budget import Budget
from ..models.category import Category
from ..models.event import Event
from ..models.expense import Expense
from ..models.notification import Notification
from ..models.owned_entity import OwnedEntity
from ..models.personal_goal import PersonalGoal
from ..models.progress_update import ProgressUpdate
from ..models.task import Task
from ..models.user import User

T = TypeVar("T")
E = TypeVar("E", bound=OwnedEntity)


class InMemoryRepository(Generic[T]):
    """get_by_id / save / delete over a dict, keyed by the record's ID."""

    def __init__(self) -> None:
        self._items: dict[str | int, T] = {}

    def _key(self, entity: T) -> str | int:
        return entity.entity_id                 # polymorphic: each model knows its ID

    def get_by_id(self, entity_id: str | int) -> T | None:
        return self._items.get(entity_id)

    def save(self, entity: T) -> None:
        self._items[self._key(entity)] = entity

    def delete(self, entity_id: str | int) -> None:
        self._items.pop(entity_id, None)


class InMemoryUserScopedRepository(InMemoryRepository[E]):
    def list_by_user(self, user_id: str) -> list[E]:
        return [item for item in self._items.values() if item.is_owned_by(user_id)]


class SequenceMixin:
    """next_id() for integer-ID repositories; never returns the same ID twice."""

    _last_id = 0

    def next_id(self) -> int:
        self._last_id = max([self._last_id, *self._items.keys()]) + 1
        return self._last_id


class InMemoryUserRepository(InMemoryRepository[User]):
    def _key(self, entity: User) -> str:
        return entity.user_id

    def get_by_email(self, normalized_email: str) -> User | None:
        return next((u for u in self._items.values() if u.email == normalized_email), None)


class InMemoryAppointmentRepository(InMemoryUserScopedRepository[Appointment]):
    def find_overlaps(self, user_id: str, appointment: Appointment,
                      exclude_id: str | None = None) -> list[Appointment]:
        return [a for a in self.list_by_user(user_id)
                if a.appointment_id != exclude_id and appointment.overlaps(a)]


class InMemoryTaskRepository(InMemoryUserScopedRepository[Task]):
    pass


class InMemoryGoalRepository(InMemoryUserScopedRepository[PersonalGoal]):
    pass


class InMemoryProgressUpdateRepository(InMemoryRepository[ProgressUpdate]):
    def _key(self, entity: ProgressUpdate) -> str:
        return entity.update_id

    def list_by_goal(self, goal_id: str) -> list[ProgressUpdate]:
        return sorted((u for u in self._items.values() if u.goal_id == goal_id),
                      key=lambda u: u.update_date)

    def delete_by_goal(self, goal_id: str) -> None:
        for update in self.list_by_goal(goal_id):
            self.delete(update.update_id)


class InMemoryEventRepository(SequenceMixin, InMemoryUserScopedRepository[Event]):
    pass


class InMemoryNotificationRepository(SequenceMixin, InMemoryUserScopedRepository[Notification]):
    pass


class InMemoryBudgetRepository(SequenceMixin, InMemoryUserScopedRepository[Budget]):
    pass


class InMemoryExpenseRepository(SequenceMixin, InMemoryUserScopedRepository[Expense]):
    def list_for_period(self, user_id: str, start_date: date, end_date: date,
                        category_id: int | None = None) -> list[Expense]:
        return [e for e in self.list_by_user(user_id)
                if start_date <= e.date <= end_date
                and (category_id is None or e.category_id == category_id)]


class InMemoryCategoryRepository(SequenceMixin, InMemoryRepository[Category]):
    def _key(self, entity: Category) -> int:
        return entity.category_id

    def list_all(self) -> list[Category]:
        return sorted(self._items.values(), key=lambda c: c.name.lower())
