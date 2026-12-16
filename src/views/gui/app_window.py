import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from tkinter import ttk

from ...controllers.appointment_controller import AppointmentController
from ...controllers.auth_controller import AuthController
from ...controllers.budget_controller import BudgetController
from ...controllers.dashboard_controller import DashboardController
from ...controllers.event_controller import EventController
from ...controllers.expense_controller import ExpenseController
from ...controllers.goal_controller import GoalController
from ...controllers.notification_controller import NotificationController
from ...controllers.task_controller import TaskController
from ...models.user import User
from .appointments_tab import AppointmentsTab
from .base_tab import BaseTab
from .budgets_tab import BudgetsTab
from .dashboard_tab import DashboardTab
from .dialogs import Dialogs
from .events_tab import EventsTab
from .goals_tab import GoalsTab
from .notifications_tab import NotificationsTab
from .profile_tab import ProfileTab
from .tasks_tab import TasksTab


@dataclass
class Controllers:
    auth: AuthController
    appointments: AppointmentController
    tasks: TaskController
    goals: GoalController
    events: EventController
    budgets: BudgetController
    expenses: ExpenseController
    dashboard: DashboardController
    notifications: NotificationController


class GuiApp(tk.Tk):
    """The desktop window: the login screen, then one tab per screen (View layer)."""

    LOGIN_FAILED = "Email or password is incorrect"      # FR-01: one general message

    def __init__(self, controllers: Controllers,
                 dialogs_factory: Callable[[tk.Misc], Dialogs] = Dialogs):
        super().__init__()
        self.title("Personal Assistant")
        self.geometry("1040x680")
        self.minsize(900, 600)
        ttk.Style(self).theme_use("clam")
        self.controllers = controllers
        self.dialogs = dialogs_factory(self)
        self.user: User | None = None
        self.tabs: list[BaseTab] = []
        self._screen: ttk.Frame | None = None
        self.show_login()

    # ---- Login and registration (UC-01, UC-02) ----
    def show_login(self) -> None:
        self.user = None
        self.tabs = []
        self._replace_screen()
        box = ttk.Frame(self._screen, padding=30)
        box.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(box, text="Personal Assistant", font=("TkDefaultFont", 18, "bold")
                  ).grid(row=0, column=0, columnspan=2, pady=(0, 18))
        self.email, self.password = tk.StringVar(), tk.StringVar()
        ttk.Label(box, text="Email").grid(row=1, column=0, sticky="w", pady=4)
        email_entry = ttk.Entry(box, textvariable=self.email, width=32)
        email_entry.grid(row=1, column=1, pady=4)
        ttk.Label(box, text="Password").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(box, textvariable=self.password, show="*", width=32).grid(row=2, column=1, pady=4)
        buttons = ttk.Frame(box)
        buttons.grid(row=3, column=1, sticky="e", pady=(12, 0))
        ttk.Button(buttons, text="Register", command=self.register).pack(side="right")
        ttk.Button(buttons, text="Log in", command=self.login).pack(side="right", padx=6)
        self.login_message = ttk.Label(box, text="", foreground="#b00020")
        self.login_message.grid(row=4, column=0, columnspan=2, pady=(10, 0))
        self.bind("<Return>", lambda _: self.login())
        email_entry.focus_set()

    def login(self) -> None:
        user = self.controllers.auth.login(self.email.get(), self.password.get())
        if user is None:
            self.login_message.configure(text=self.LOGIN_FAILED, foreground="#b00020")
            return
        self.show_main(user)

    def register(self) -> None:
        try:
            self.controllers.auth.register(self.email.get(), self.password.get())
        except ValueError as exc:
            self.login_message.configure(text=str(exc), foreground="#b00020")
            return
        self.password.set("")
        self.login_message.configure(text="Account created. Please log in.",   # UC-01 step 7
                                     foreground="#2e7d32")

    # ---- Main window ----
    def show_main(self, user: User) -> None:
        self.user = user
        self.unbind("<Return>")
        self._replace_screen()
        header = ttk.Frame(self._screen, padding=(12, 8))
        header.pack(fill="x")
        ttk.Label(header, text=f"Signed in as {user.email}").pack(side="left")
        ttk.Button(header, text="Log out", command=self.show_login).pack(side="right")
        self.badge = ttk.Label(header, text="", foreground="#b00020")
        self.badge.pack(side="right", padx=12)

        self.notebook = ttk.Notebook(self._screen)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        c, uid, d = self.controllers, user.user_id, self.dialogs
        self.tabs = [DashboardTab(self.notebook, uid, d, c.dashboard, c.expenses),
                     AppointmentsTab(self.notebook, uid, d, c.appointments),
                     TasksTab(self.notebook, uid, d, c.tasks),
                     GoalsTab(self.notebook, uid, d, c.goals),
                     EventsTab(self.notebook, uid, d, c.events),
                     BudgetsTab(self.notebook, uid, d, c.budgets, c.expenses),
                     NotificationsTab(self.notebook, uid, d, c.notifications),
                     ProfileTab(self.notebook, uid, d, c.auth)]
        for tab in self.tabs:
            self.notebook.add(tab, text=tab.title)
        self.notebook.bind("<<NotebookTabChanged>>", lambda _: self.refresh_current())
        self.refresh_current()                      # UC-02 step 5: the dashboard first
        self._keep_badge_updated()

    def _keep_badge_updated(self) -> None:
        """Reminders become due while the app is open, so the count is checked every few seconds."""
        if self.user is not None:
            self.update_badge()
            self.after(3000, self._keep_badge_updated)

    def refresh_current(self) -> None:
        """Polymorphism: any tab is refreshed the same way, whatever it shows."""
        if not self.tabs:
            return
        self.tabs[self.notebook.index(self.notebook.select())].refresh()
        self.update_badge()

    def update_badge(self) -> None:
        if self.user is None or not self.tabs:
            return
        count = len(self.controllers.notifications.list_due(self.user.user_id))
        self.badge.configure(text=f"{count} new notification(s)" if count else "")
        notifications_tab = next(t for t in self.tabs if isinstance(t, NotificationsTab))
        self.notebook.tab(notifications_tab, text=f"Notifications ({count})" if count
                          else "Notifications")

    def _replace_screen(self) -> None:
        if self._screen is not None:
            self._screen.destroy()
        self._screen = ttk.Frame(self)
        self._screen.pack(fill="both", expand=True)
