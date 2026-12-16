from datetime import date
from uuid import uuid4

from ..models.task import Task
from ..repositories.interfaces import TaskRepository
from .ownership import get_owned


class TaskService:
    """UC-06: tasks with due date, priority and status (FR-05)."""

    _PRIORITY_ORDER = {p: i for i, p in enumerate(Task.PRIORITIES)}

    def __init__(self, tasks: TaskRepository):
        self._tasks = tasks

    def list_tasks(self, user_id: str) -> list[Task]:
        """UC-06 step 2: by due date, then High before Low."""
        return sorted(self._tasks.list_by_user(user_id),
                      key=lambda t: (t.due_date, self._PRIORITY_ORDER[t.priority]))

    def create_task(self, user_id: str, title: str, due_date: date, priority: str) -> Task:
        """UC-06 steps 4-7: saved as Pending."""
        task = Task(uuid4().hex, user_id, title, due_date, priority)
        self._tasks.save(task)
        return task

    def update_task(self, user_id: str, task_id: str, title: str, due_date: date,
                    priority: str) -> bool:
        """UC-06 A2. A new validated version replaces the old one (keeps the status)."""
        task = get_owned(self._tasks, user_id, task_id)
        if task is None:
            return False
        self._tasks.save(Task(task_id, user_id, title, due_date, priority, task.status))
        return True

    def update_status(self, user_id: str, task_id: str, status: str) -> bool:
        """UC-06 A4: any direction between Pending, In Progress and Completed."""
        task = get_owned(self._tasks, user_id, task_id)
        if task is None:
            return False
        task.update_status(status)
        self._tasks.save(task)
        return True

    def delete_task(self, user_id: str, task_id: str) -> bool:
        """UC-06 A3."""
        if get_owned(self._tasks, user_id, task_id) is None:
            return False
        self._tasks.delete(task_id)
        return True
