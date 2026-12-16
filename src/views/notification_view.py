from ..controllers.notification_controller import NotificationController
from ..models.notification import Notification
from .base_view import ScreenView


class NotificationView(ScreenView):
    """In-app notifications (A-14). Each notification decides its own text."""

    menu_title = "Notifications"

    def __init__(self, notification_controller: NotificationController):
        self._notification_controller = notification_controller

    def render(self, data: list[Notification]) -> str:
        # Polymorphism: EventReminder and BudgetAlert each override display_text().
        return self.section("Notifications", (n.display_text() for n in data),
                            "No new notifications.")

    def count(self, user_id: str) -> int:
        return len(self._notification_controller.list_due(user_id))

    def run(self, user_id: str) -> None:
        self._user_id = user_id
        self.run_menu(self.menu_title, [("View new notifications", self._list),
                                        ("Mark all as read", self._mark_all)])

    def _list(self) -> None:
        self.show(self.render(self._notification_controller.list_due(self._user_id)))

    def _mark_all(self) -> None:
        for notification in self._notification_controller.list_due(self._user_id):
            self._notification_controller.mark_read(self._user_id, notification.notification_id)
        self.show("All notifications marked as read.")
