from datetime import date

from ..models.personal_goal import PersonalGoal
from ..models.progress_update import ProgressUpdate
from ..services.goal_service import GoalService


class GoalController:
    """Receives the goal screen's requests and passes them to GoalService (no business logic)."""

    def __init__(self, service: GoalService):
        self._service = service

    def list_goals(self, user_id: str) -> list[PersonalGoal]:
        return self._service.list_goals(user_id)

    def create_goal(self, user_id: str, title: str, target_date: date) -> PersonalGoal:
        return self._service.create_goal(user_id, title, target_date)

    def update_goal(self, user_id: str, goal_id: str, title: str, target_date: date) -> bool:
        return self._service.update_goal(user_id, goal_id, title, target_date)

    def set_completed(self, user_id: str, goal_id: str, completed: bool) -> bool:
        return self._service.set_completed(user_id, goal_id, completed)

    def record_progress(self, user_id: str, goal_id: str,
                        description: str) -> ProgressUpdate | None:
        return self._service.record_progress(user_id, goal_id, description)

    def list_progress(self, user_id: str, goal_id: str) -> list[ProgressUpdate]:
        return self._service.list_progress(user_id, goal_id)

    def delete_goal(self, user_id: str, goal_id: str) -> bool:
        return self._service.delete_goal(user_id, goal_id)
