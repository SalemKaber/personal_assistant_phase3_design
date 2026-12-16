from datetime import datetime

from ..models.alert_type import AlertType
from ..models.budget import Budget
from ..models.budget_alert import BudgetAlert
from ..models.event import Event
from ..models.event_reminder import EventReminder
from ..models.notification import Notification
from ..repositories.interfaces import NotificationRepository, UserRepository
from .ownership import get_owned


class NotificationService:
    """In-app notifications: budget alerts (FR-10), event reminders (FR-07) and the list
    the user sees (A-14). Respects the user's notification setting (A-09)."""

    def __init__(self, notification_repository: NotificationRepository,
                 user_repository: UserRepository):
        self._notifications = notification_repository
        self._users = user_repository

    def create_budget_alert(self, budget: Budget, alert: AlertType,
                            spent: float) -> BudgetAlert | None:
        user = self._users.get_by_id(budget.user_id)
        if alert is AlertType.NONE or user is None or not user.notifications_enabled:
            return None
        now = datetime.now()
        notification = BudgetAlert(
            self._notifications.next_id(), user.user_id,
            f"Spent: {spent}, Budget: {budget.amount}.", True, now, now,
            budget_id=budget.budget_id, alert_type=alert,
            budget_amount=budget.amount, threshold_percent=budget.threshold_percent)
        # One alert per budget, limit setting and level.
        if any(isinstance(n, BudgetAlert) and n.dedup_key == notification.dedup_key
               for n in self._notifications.list_by_user(user.user_id)):
            return None
        self._notifications.save(notification)
        return notification

    def schedule_reminder(self, event: Event, remind_at: datetime) -> EventReminder | None:
        """FR-07: nothing is scheduled when notifications are off (A-09)."""
        user = self._users.get_by_id(event.user_id)
        if user is None or not user.notifications_enabled:
            return None
        reminder = EventReminder(
            self._notifications.next_id(), event.user_id, event.title, True,
            remind_at, datetime.now(), event_id=event.event_id)
        self._notifications.save(reminder)
        return reminder

    def cancel_reminders(self, user_id: str, event_id: int) -> None:
        for item in list(self._notifications.list_by_user(user_id)):
            if isinstance(item, EventReminder) and item.event_id == event_id:
                self._notifications.delete(item.notification_id)

    def list_due(self, user_id: str, now: datetime | None = None) -> list[Notification]:
        """Unread, enabled notifications whose time has come, newest first."""
        now = now or datetime.now()
        due = [n for n in self._notifications.list_by_user(user_id) if n.is_due(now)]
        return sorted(due, key=lambda n: n.notification_date, reverse=True)

    def mark_read(self, user_id: str, notification_id: int) -> bool:
        notification = get_owned(self._notifications, user_id, notification_id)
        if notification is None:
            return False
        notification.mark_read()
        self._notifications.save(notification)
        return True
