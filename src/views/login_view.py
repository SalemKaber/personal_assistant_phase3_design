from ..controllers.auth_controller import AuthController
from ..models.user import User
from .base_view import BaseView, Cancelled


class LoginView(BaseView):
    """Registration and login screens (UC-01, UC-02)."""

    LOGIN_FAILED = "Email or password is incorrect"      # FR-01: one general message

    def __init__(self, auth_controller: AuthController):
        self._auth_controller = auth_controller

    def render(self, data: User | None) -> str:
        if data is None:
            return self.error(self.LOGIN_FAILED)
        notifications = "on" if data.notifications_enabled else "off"
        return f"Signed in as {data.email} (notifications {notifications})"

    def run(self) -> User | None:
        """Until the user logs in (returns the User) or chooses Exit (returns None)."""
        while True:
            choice = self._menu_choice("Personal Assistant", ["Log in", "Register", "Exit"])
            try:
                if choice == 0:
                    user = self._auth_controller.login(self.ask("Email"), self.ask("Password"))
                    self.show(self.render(user))
                    if user is not None:
                        return user
                elif choice == 1:
                    self._register()
                else:
                    return None
            except Cancelled:
                self.show("Cancelled.")

    def _register(self) -> None:
        email, password = self.ask("Email"), self.ask("Password (at least 8 characters)")
        _, error = self.attempt(self._auth_controller.register, email, password)
        self.show(error or "Account created. Please log in.")   # UC-01 step 7
