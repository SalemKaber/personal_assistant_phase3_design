"""JSON file persistence (data/*.json). Each class reuses the in-memory repository's logic
(inheritance) and adds loading at start-up and writing after every change."""
from __future__ import annotations

import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import memory
from . import serializers as s


class JsonFileMixin:
    """Loads all records from one JSON file when created; rewrites the file on save/delete.

    The file is written to a temporary file first and then renamed, so a crash while
    writing never leaves a half-written file.
    """

    file_name: str
    to_dict: Callable[[Any], dict]
    from_dict: Callable[[dict], Any]

    def __init__(self, data_dir: str | Path) -> None:
        super().__init__()
        self._path = Path(data_dir) / self.file_name
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        with self._path.open(encoding="utf-8") as file:
            for record in json.load(file):
                entity = type(self).from_dict(record)
                self._items[self._key(entity)] = entity

    def _write(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump([type(self).to_dict(e) for e in self._items.values()], file,
                      indent=2, ensure_ascii=False)
        os.replace(temporary, self._path)

    def save(self, entity) -> None:
        super().save(entity)
        self._write()

    def delete(self, entity_id) -> None:
        super().delete(entity_id)
        self._write()


class JsonUserRepository(JsonFileMixin, memory.InMemoryUserRepository):
    file_name = "users.json"
    to_dict = staticmethod(s.user_to_dict)
    from_dict = staticmethod(s.user_from_dict)


class JsonAppointmentRepository(JsonFileMixin, memory.InMemoryAppointmentRepository):
    file_name = "appointments.json"
    to_dict = staticmethod(s.appointment_to_dict)
    from_dict = staticmethod(s.appointment_from_dict)


class JsonTaskRepository(JsonFileMixin, memory.InMemoryTaskRepository):
    file_name = "tasks.json"
    to_dict = staticmethod(s.task_to_dict)
    from_dict = staticmethod(s.task_from_dict)


class JsonGoalRepository(JsonFileMixin, memory.InMemoryGoalRepository):
    file_name = "goals.json"
    to_dict = staticmethod(s.goal_to_dict)
    from_dict = staticmethod(s.goal_from_dict)


class JsonProgressUpdateRepository(JsonFileMixin, memory.InMemoryProgressUpdateRepository):
    file_name = "progress_updates.json"
    to_dict = staticmethod(s.progress_to_dict)
    from_dict = staticmethod(s.progress_from_dict)


class JsonEventRepository(JsonFileMixin, memory.InMemoryEventRepository):
    file_name = "events.json"
    to_dict = staticmethod(s.event_to_dict)
    from_dict = staticmethod(s.event_from_dict)


class JsonNotificationRepository(JsonFileMixin, memory.InMemoryNotificationRepository):
    file_name = "notifications.json"
    to_dict = staticmethod(s.notification_to_dict)
    from_dict = staticmethod(s.notification_from_dict)


class JsonBudgetRepository(JsonFileMixin, memory.InMemoryBudgetRepository):
    file_name = "budgets.json"
    to_dict = staticmethod(s.budget_to_dict)
    from_dict = staticmethod(s.budget_from_dict)


class JsonExpenseRepository(JsonFileMixin, memory.InMemoryExpenseRepository):
    file_name = "expenses.json"
    to_dict = staticmethod(s.expense_to_dict)
    from_dict = staticmethod(s.expense_from_dict)


class JsonCategoryRepository(JsonFileMixin, memory.InMemoryCategoryRepository):
    file_name = "categories.json"
    to_dict = staticmethod(s.category_to_dict)
    from_dict = staticmethod(s.category_from_dict)
