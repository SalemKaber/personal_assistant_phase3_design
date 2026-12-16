from ..controllers.goal_controller import GoalController
from ..models.personal_goal import PersonalGoal
from ..models.progress_update import ProgressUpdate
from .base_view import ScreenView


class GoalView(ScreenView):
    """Personal goals and their progress updates (UC-07)."""

    menu_title = "Personal goals"

    def __init__(self, goal_controller: GoalController):
        self._goal_controller = goal_controller

    def format_goal(self, goal: PersonalGoal) -> str:
        return f"{goal.title} (target {goal.target_date}, {goal.status})"

    def render(self, data: list[PersonalGoal]) -> str:
        return self.section("Goals", (self.format_goal(g) for g in data), "No goals yet.")

    def render_progress(self, goal: PersonalGoal, updates: list[ProgressUpdate]) -> str:
        return self.section(f"Progress: {goal.title}",
                            (f"{u.update_date}: {u.description}" for u in updates),
                            "No progress recorded yet.")

    def run(self, user_id: str) -> None:
        self._user_id = user_id
        self.run_menu(self.menu_title, [
            ("View goals", self._list), ("Add goal", self._add), ("Edit goal", self._edit),
            ("Record progress", self._record), ("View progress", self._progress),
            ("Mark completed / reopen", self._toggle), ("Delete goal", self._delete)])

    def _goals(self) -> list[PersonalGoal]:
        return self._goal_controller.list_goals(self._user_id)

    def _pick(self) -> PersonalGoal | None:
        return self.pick("Which goal?", self._goals(), self.format_goal)

    def _list(self) -> None:
        self.show(self.render(self._goals()))

    def _add(self) -> None:
        goal = self._goal_controller.create_goal(self._user_id, self.ask("Title"),
                                                 self.ask_date("Target date"))
        self.show(f"Goal added: {self.format_goal(goal)}")

    def _edit(self) -> None:
        goal = self._pick()
        if goal is None:
            return
        self._goal_controller.update_goal(self._user_id, goal.goal_id,
                                          self.ask("Title", goal.title),
                                          self.ask_date("Target date", goal.target_date))
        self.show("Goal updated.")

    def _record(self) -> None:
        goal = self._pick()
        if goal is None:
            return
        self._goal_controller.record_progress(self._user_id, goal.goal_id,
                                              self.ask("What progress did you make?"))
        self.show("Progress saved.")

    def _progress(self) -> None:
        goal = self._pick()
        if goal is not None:
            self.show(self.render_progress(
                goal, self._goal_controller.list_progress(self._user_id, goal.goal_id)))

    def _toggle(self) -> None:
        goal = self._pick()
        if goal is None:
            return
        self._goal_controller.set_completed(self._user_id, goal.goal_id, goal.is_active)
        self.show("Goal marked Completed." if goal.is_active else "Goal is Active again.")

    def _delete(self) -> None:
        goal = self._pick()
        if goal and self.confirm(f"Delete '{goal.title}' and its progress?"):
            self._goal_controller.delete_goal(self._user_id, goal.goal_id)
            self.show("Goal deleted.")
