from ...controllers.task_controller import TaskController
from ...models.task import Task
from .base_tab import BaseTab
from .dialogs import Field


class TasksTab(BaseTab):
    """UC-06. Each status has its own colour and marker so they are easy to tell apart (FR-05)."""

    title = "Tasks"
    COLOURS = {"Pending": "#fff4d6", "In Progress": "#dcecff", "Completed": "#dff3e3"}
    MARKERS = {"Pending": "○", "In Progress": "◐", "Completed": "●"}

    def __init__(self, master, user_id, dialogs, controller: TaskController):
        super().__init__(master, user_id, dialogs)
        self._controller = controller
        self._table = self.make_table(self, [("status", "Status", 130), ("title", "Title", 320),
                                             ("due", "Due date", 110), ("priority", "Priority", 90)])
        for status, colour in self.COLOURS.items():
            self._table.tag_configure(status, background=colour)
        self.make_buttons(self, [("Add task", self.add), ("Edit", self.edit),
                                 ("Change status", self.change_status), ("Delete", self.delete)])

    def _fields(self):
        return [Field("title", "Title"), Field("due_date", "Due date", "date"),
                Field("priority", "Priority", "choice", Task.PRIORITIES)]

    def refresh(self) -> None:
        self.fill(self._table, self._controller.list_tasks(self.user_id),
                  lambda t: (f"{self.MARKERS[t.status]} {t.status}", t.title, t.due_date,
                             t.priority), tag=lambda t: t.status)

    def add(self) -> None:
        if self.form_until_valid("Add task", self._fields(), None, lambda v:
                                 self._controller.create_task(self.user_id, **v)):
            self.refresh()

    def edit(self) -> None:
        task = self.selected(self._table, "a task")
        if task and self.form_until_valid(
                "Edit task", self._fields(),
                {"title": task.title, "due_date": task.due_date, "priority": task.priority},
                lambda v: self._controller.update_task(self.user_id, task.task_id, **v)):
            self.refresh()

    def change_status(self) -> None:
        task = self.selected(self._table, "a task")
        if task is None:
            return
        values = self.dialogs.form("Change status",
                                   [Field("status", "Status", "choice", Task.STATUSES)],
                                   {"status": task.status})
        if values and self.call(self._controller.update_status, self.user_id, task.task_id,
                                values["status"]):
            self.refresh()

    def delete(self) -> None:
        task = self.selected(self._table, "a task")
        if task and self.dialogs.confirm(f"Delete the task '{task.title}'?"):
            self._controller.delete_task(self.user_id, task.task_id)
            self.refresh()
