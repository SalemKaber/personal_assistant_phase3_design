from ..controllers.auth_controller import AuthController
from ..models.user import User
from .base_view import ScreenView


class ProfileView(ScreenView):
    """Profile settings and password change (UC-03)."""

    menu_title = "Profile and settings"

    def __init__(self, auth_controller: AuthController):
        self._auth_controller = auth_controller

    def render(self, data: User) -> str:
        notifications = "on" if data.notifications_enabled else "off"
        return f"Email: {data.email}\nNotifications: {notifications}\nCurrency: {data.currency}"

    def run(self, user_id: str) -> None:
        self._user_id = user_id
        self.run_menu(self.menu_title, [
            ("View profile", self._view), ("Change email", self._email),
            ("Turn notifications on/off", self._notifications),
            ("Change password", self._password)])

    def _user(self) -> User:
        return self._auth_controller.get_user(self._user_id)

    def _view(self) -> None:
        self.show(self.render(self._user()))

    def _email(self) -> None:
        user = self._user()
        self._auth_controller.update_profile(self._user_id, self.ask("New email", user.email),
                                             user.notifications_enabled)
        self.show("Email updated.")

    def _notifications(self) -> None:
        user = self._user()
        self._auth_controller.update_profile(self._user_id, user.email,
                                             not user.notifications_enabled)
        self.show(f"Notifications are now {'off' if user.notifications_enabled else 'on'}.")

    def _password(self) -> None:
        changed = self._auth_controller.change_password(
            self._user_id, self.ask("Current password"), self.ask("New password"))
        self.show("Password changed." if changed else self.error("Current password is incorrect."))
