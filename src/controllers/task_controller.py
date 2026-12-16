from datetime import date

from ..models.task import Task
from ..services.task_service import TaskService


class TaskController:
    """Receives the task screen's requests and passes them to TaskService (no business logic)."""

    def __init__(self, service: TaskService):
        self._service = service

    def list_tasks(self, user_id: str) -> list[Task]:
        return self._service.list_tasks(user_id)

    def create_task(self, user_id: str, title: str, due_date: date, priority: str) -> Task:
        return self._service.create_task(user_id, title, due_date, priority)

    def update_task(self, user_id: str, task_id: str, title: str, due_date: date,
                    priority: str) -> bool:
        return self._service.update_task(user_id, task_id, title, due_date, priority)

    def update_status(self, user_id: str, task_id: str, status: str) -> bool:
        return self._service.update_status(user_id, task_id, status)

    def delete_task(self, user_id: str, task_id: str) -> bool:
        return self._service.delete_task(user_id, task_id)
