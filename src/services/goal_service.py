from datetime import date
from uuid import uuid4

from ..models.personal_goal import PersonalGoal
from ..models.progress_update import ProgressUpdate
from ..repositories.interfaces import GoalRepository, ProgressUpdateRepository
from .ownership import get_owned


class GoalService:
    """UC-07: personal goals and manual progress (FR-06, A-07)."""

    def __init__(self, goals: GoalRepository, progress_updates: ProgressUpdateRepository):
        self._goals = goals
        self._progress_updates = progress_updates

    def list_goals(self, user_id: str) -> list[PersonalGoal]:
        """UC-07 step 2: active goals first, then by target date."""
        return sorted(self._goals.list_by_user(user_id),
                      key=lambda g: (not g.is_active, g.target_date))

    def create_goal(self, user_id: str, title: str, target_date: date) -> PersonalGoal:
        """UC-07 steps 4-7: saved as Active."""
        goal = PersonalGoal(uuid4().hex, user_id, title, target_date)
        self._goals.save(goal)
        return goal

    def update_goal(self, user_id: str, goal_id: str, title: str, target_date: date) -> bool:
        """UC-07 A2. A new validated version replaces the old one (keeps the status)."""
        goal = get_owned(self._goals, user_id, goal_id)
        if goal is None:
            return False
        self._goals.save(PersonalGoal(goal_id, user_id, title, target_date, goal.status))
        return True

    def set_completed(self, user_id: str, goal_id: str, completed: bool) -> bool:
        """UC-07 A6: mark Completed or reopen as Active."""
        goal = get_owned(self._goals, user_id, goal_id)
        if goal is None:
            return False
        goal.complete() if completed else goal.reopen()
        self._goals.save(goal)
        return True

    def record_progress(self, user_id: str, goal_id: str,
                        description: str) -> ProgressUpdate | None:
        """UC-07 steps 8-10. None if the goal is not the user's; ValueError if empty (A4)."""
        if get_owned(self._goals, user_id, goal_id) is None:
            return None
        update = ProgressUpdate(uuid4().hex, goal_id, description, date.today())
        self._progress_updates.save(update)
        return update

    def list_progress(self, user_id: str, goal_id: str) -> list[ProgressUpdate]:
        if get_owned(self._goals, user_id, goal_id) is None:
            return []
        return self._progress_updates.list_by_goal(goal_id)

    def delete_goal(self, user_id: str, goal_id: str) -> bool:
        """UC-07 A3. Its progress updates are deleted too (composition)."""
        if get_owned(self._goals, user_id, goal_id) is None:
            return False
        self._progress_updates.delete_by_goal(goal_id)
        self._goals.delete(goal_id)
        return True
