from ..controllers.task_controller import TaskController
from ..models.task import Task
from .base_view import ScreenView


class TaskView(ScreenView):
    """Task screen (UC-06). Each status has its own marker so they are easy to tell apart (FR-05)."""

    menu_title = "Tasks"
    STATUS_MARKERS = {"Pending": "[ ]", "In Progress": "[~]", "Completed": "[x]"}

    def __init__(self, task_controller: TaskController):
        self._task_controller = task_controller

    def format_task(self, task: Task) -> str:
        return (f"{self.STATUS_MARKERS[task.status]} {task.title} "
                f"(due {task.due_date}, {task.priority}, {task.status})")

    def render(self, data: list[Task]) -> str:
        return self.section("Tasks", (self.format_task(t) for t in data), "No tasks yet.")

    def run(self, user_id: str) -> None:
        self._user_id = user_id
        self.run_menu(self.menu_title, [
            ("View tasks", self._list), ("Add task", self._add), ("Edit task", self._edit),
            ("Change status", self._status), ("Delete task", self._delete)])

    def _tasks(self) -> list[Task]:
        return self._task_controller.list_tasks(self._user_id)

    def _list(self) -> None:
        self.show(self.render(self._tasks()))

    def _add(self) -> None:
        title = self.ask("Title")
        due = self.ask_date("Due date")
        priority = Task.PRIORITIES[self.choose("Priority", Task.PRIORITIES)]
        task = self._task_controller.create_task(self._user_id, title, due, priority)
        self.show(f"Task added: {self.format_task(task)}")

    def _edit(self) -> None:
        task = self.pick("Which task?", self._tasks(), self.format_task)
        if task is None:
            return
        title = self.ask("Title", task.title)
        due = self.ask_date("Due date", task.due_date)
        priority = Task.PRIORITIES[self.choose(f"Priority (now {task.priority})", Task.PRIORITIES)]
        self._task_controller.update_task(self._user_id, task.task_id, title, due, priority)
        self.show("Task updated.")

    def _status(self) -> None:
        task = self.pick("Which task?", self._tasks(), self.format_task)
        if task is None:
            return
        status = Task.STATUSES[self.choose("New status", Task.STATUSES)]
        self._task_controller.update_status(self._user_id, task.task_id, status)
        self.show(f"Status is now {self.STATUS_MARKERS[status]} {status}.")

    def _delete(self) -> None:
        task = self.pick("Which task?", self._tasks(), self.format_task)
        if task and self.confirm(f"Delete '{task.title}'?"):
            self._task_controller.delete_task(self._user_id, task.task_id)
            self.show("Task deleted.")
