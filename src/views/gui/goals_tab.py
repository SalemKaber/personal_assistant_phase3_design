from ...controllers.goal_controller import GoalController
from .base_tab import BaseTab
from .dialogs import Field


class GoalsTab(BaseTab):
    """UC-07: goals with target dates and manual progress updates."""

    title = "Goals"

    def __init__(self, master, user_id, dialogs, controller: GoalController):
        super().__init__(master, user_id, dialogs)
        self._controller = controller
        self._table = self.make_table(self, [("title", "Goal", 340), ("target", "Target date", 120),
                                             ("status", "Status", 110), ("updates", "Updates", 80)])
        self._table.tag_configure("Completed", foreground="#2e7d32")
        self.make_buttons(self, [("Add goal", self.add), ("Edit", self.edit),
                                 ("Record progress", self.record), ("View progress", self.progress),
                                 ("Complete / Reopen", self.toggle), ("Delete", self.delete)])

    def _fields(self):
        return [Field("title", "Title"), Field("target_date", "Target date", "date")]

    def refresh(self) -> None:
        self.fill(self._table, self._controller.list_goals(self.user_id),
                  lambda g: (g.title, g.target_date, g.status,
                             len(self._controller.list_progress(self.user_id, g.goal_id))),
                  tag=lambda g: g.status)

    def add(self) -> None:
        if self.form_until_valid("Add goal", self._fields(), None, lambda v:
                                 self._controller.create_goal(self.user_id, **v)):
            self.refresh()

    def edit(self) -> None:
        goal = self.selected(self._table, "a goal")
        if goal and self.form_until_valid(
                "Edit goal", self._fields(), {"title": goal.title, "target_date": goal.target_date},
                lambda v: self._controller.update_goal(self.user_id, goal.goal_id, **v)):
            self.refresh()

    def record(self) -> None:
        goal = self.selected(self._table, "a goal")
        if goal and self.form_until_valid(
                f"Progress: {goal.title}", [Field("description", "What did you achieve?")], None,
                lambda v: self._controller.record_progress(self.user_id, goal.goal_id,
                                                           v["description"])):
            self.refresh()

    def progress(self) -> None:
        goal = self.selected(self._table, "a goal")
        if goal:
            updates = self._controller.list_progress(self.user_id, goal.goal_id)
            lines = [f"{u.update_date}: {u.description}" for u in updates]
            self.dialogs.text(f"Progress: {goal.title}",
                              "\n".join(lines) or "No progress recorded yet.")

    def toggle(self) -> None:
        goal = self.selected(self._table, "a goal")
        if goal:
            self._controller.set_completed(self.user_id, goal.goal_id, goal.is_active)
            self.refresh()

    def delete(self) -> None:
        goal = self.selected(self._table, "a goal")
        if goal and self.dialogs.confirm(f"Delete '{goal.title}' and its progress updates?"):
            self._controller.delete_goal(self.user_id, goal.goal_id)
            self.refresh()
