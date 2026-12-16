import tkinter as tk

from ...controllers.notification_controller import NotificationController
from .base_tab import BaseTab


class NotificationsTab(BaseTab):
    """In-app notifications (A-14): event reminders and budget alerts."""

    title = "Notifications"

    def __init__(self, master, user_id, dialogs, controller: NotificationController):
        super().__init__(master, user_id, dialogs)
        self._controller = controller
        self._list = tk.Listbox(self, height=16, activestyle="none")
        self._list.pack(fill="both", expand=True)
        self.make_buttons(self, [("Mark all as read", self.mark_all_read)])

    def count(self) -> int:
        return len(self._controller.list_due(self.user_id))

    def refresh(self) -> None:
        self._list.delete(0, "end")
        due = self._controller.list_due(self.user_id)
        # Polymorphism: each notification type writes its own text (display_text).
        for notification in due:
            self._list.insert("end", notification.display_text())
        if not due:
            self._list.insert("end", "No new notifications.")

    def mark_all_read(self) -> None:
        for notification in self._controller.list_due(self.user_id):
            self._controller.mark_read(self.user_id, notification.notification_id)
        self.refresh()
