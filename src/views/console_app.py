from .base_view import BaseView, ScreenView
from .dashboard_view import DashboardView
from .login_view import LoginView
from .notification_view import NotificationView


class ConsoleApp(BaseView):
    """The console user interface: login, then the main menu of screens.

    Every screen is opened through ScreenView.run(user_id), so the menu does not need
    to know which screen it is (polymorphism). Adding a screen = adding it to the list.
    """

    def __init__(self, login_view: LoginView, dashboard_view: DashboardView,
                 notification_view: NotificationView, screens: list[ScreenView]):
        self._login_view = login_view
        self._dashboard_view = dashboard_view
        self._notification_view = notification_view
        self._screens = screens

    def render(self, data: int) -> str:
        return f"You have {data} new notification(s)." if data else "No new notifications."

    def run(self) -> None:
        try:
            while True:
                user = self._login_view.run()
                if user is None:
                    break
                self._dashboard_view.show_dashboard(user.user_id)   # UC-02 step 5
                if not self._main_menu(user.user_id):
                    break
        except (EOFError, KeyboardInterrupt):
            pass
        self.show("Goodbye.")

    def _main_menu(self, user_id: str) -> bool:
        """False when the user chooses Exit; True for Log out."""
        options = [screen.menu_title for screen in self._screens] + ["Log out", "Exit"]
        while True:
            self.show(f"\n{self.render(self._notification_view.count(user_id))}")
            choice = self._menu_choice("Main menu", options)
            if choice < len(self._screens):
                self._screens[choice].run(user_id)
            else:
                return choice == len(self._screens)
