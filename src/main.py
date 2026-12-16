"""Entry point and composition root: the only place that chooses concrete classes.

build_app() creates repositories -> services -> controllers -> views and connects them
(dependency injection). Swapping the in-memory repositories for JSON/SQLite ones
(Person 3) only changes the repository lines below.
"""
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .controllers.appointment_controller import AppointmentController
from .controllers.auth_controller import AuthController
from .controllers.budget_controller import BudgetController
from .controllers.dashboard_controller import DashboardController
from .controllers.event_controller import EventController
from .controllers.expense_controller import ExpenseController
from .controllers.goal_controller import GoalController
from .controllers.notification_controller import NotificationController
from .controllers.task_controller import TaskController
from .models.budget_calculator import BudgetCalculator
from .repositories import interfaces as repo
from .repositories import json_repositories as json_repo
from .repositories import memory
from .services.appointment_service import AppointmentService
from .services.auth_service import AuthService
from .services.budget_calculation_service import BudgetCalculationService
from .services.budget_service import BudgetService
from .services.dashboard_service import DashboardService
from .services.event_service import EventService
from .services.expense_service import ExpenseService
from .services.goal_service import GoalService
from .services.notification_service import NotificationService
from .services.task_service import TaskService
from .views.appointment_view import AppointmentView
from .views.budget_view import BudgetView
from .views.console_app import ConsoleApp
from .views.dashboard_view import DashboardView
from .views.event_view import EventView
from .views.goal_view import GoalView
from .views.login_view import LoginView
from .views.notification_view import NotificationView
from .views.profile_view import ProfileView
from .views.task_view import TaskView


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DEFAULT_CATEGORIES = ("Food", "Transport", "Bills", "Education", "Health", "Entertainment",
                      "Other")


@dataclass
class Repositories:
    users: repo.UserRepository
    appointments: repo.AppointmentRepository
    tasks: repo.TaskRepository
    goals: repo.GoalRepository
    progress_updates: repo.ProgressUpdateRepository
    events: repo.EventRepository
    notifications: repo.NotificationRepository
    budgets: repo.BudgetRepository
    expenses: repo.ExpenseRepository
    categories: repo.CategoryRepository


def json_repositories(data_dir: Path) -> Repositories:
    """Saved in data/*.json; kept between runs."""
    return Repositories(*(cls(data_dir) for cls in (
        json_repo.JsonUserRepository, json_repo.JsonAppointmentRepository,
        json_repo.JsonTaskRepository, json_repo.JsonGoalRepository,
        json_repo.JsonProgressUpdateRepository, json_repo.JsonEventRepository,
        json_repo.JsonNotificationRepository, json_repo.JsonBudgetRepository,
        json_repo.JsonExpenseRepository, json_repo.JsonCategoryRepository)))


def memory_repositories() -> Repositories:
    """Kept in memory only (tests)."""
    return Repositories(
        memory.InMemoryUserRepository(), memory.InMemoryAppointmentRepository(),
        memory.InMemoryTaskRepository(), memory.InMemoryGoalRepository(),
        memory.InMemoryProgressUpdateRepository(), memory.InMemoryEventRepository(),
        memory.InMemoryNotificationRepository(), memory.InMemoryBudgetRepository(),
        memory.InMemoryExpenseRepository(), memory.InMemoryCategoryRepository())


@dataclass
class App:
    repositories: Repositories
    budget_calculation: BudgetCalculationService
    auth: AuthController
    appointments: AppointmentController
    tasks: TaskController
    goals: GoalController
    events: EventController
    budgets: BudgetController
    expenses: ExpenseController
    dashboard: DashboardController
    notifications: NotificationController
    login_view: LoginView
    appointment_view: AppointmentView
    task_view: TaskView
    goal_view: GoalView
    event_view: EventView
    budget_view: BudgetView
    dashboard_view: DashboardView
    notification_view: NotificationView
    profile_view: ProfileView

    def gui(self):
        """The desktop window (Tkinter). Imported here so the console still works on a
        Python without Tkinter."""
        from .views.gui.app_window import Controllers, GuiApp
        return GuiApp(Controllers(self.auth, self.appointments, self.tasks, self.goals,
                                  self.events, self.budgets, self.expenses, self.dashboard,
                                  self.notifications))

    def console(self) -> ConsoleApp:
        screens = [self.dashboard_view, self.appointment_view, self.task_view, self.goal_view,
                   self.event_view, self.budget_view, self.notification_view, self.profile_view]
        return ConsoleApp(self.login_view, self.dashboard_view, self.notification_view, screens)


def build_app(data_dir: Path | None = None) -> App:
    """data_dir given: JSON files there. None: in memory (used by the tests)."""
    # Data access: the only line that decides where data is stored (DIP).
    repos = json_repositories(data_dir) if data_dir is not None else memory_repositories()

    # Services (business logic).
    notification_service = NotificationService(repos.notifications, repos.users)
    budget_calculation = BudgetCalculationService(repos.budgets, repos.expenses,
                                                  BudgetCalculator(), notification_service)

    # Controllers.
    auth = AuthController(AuthService(repos.users))
    appointments = AppointmentController(AppointmentService(repos.appointments))
    tasks = TaskController(TaskService(repos.tasks))
    goals = GoalController(GoalService(repos.goals, repos.progress_updates))
    events = EventController(EventService(repos.events, notification_service))
    budgets = BudgetController(BudgetService(repos.budgets, budget_calculation))
    expenses = ExpenseController(ExpenseService(repos.expenses, repos.categories,
                                                budget_calculation))
    dashboard = DashboardController(DashboardService(
        repos.appointments, repos.tasks, repos.events, repos.goals, repos.budgets,
        repos.expenses, repos.categories, budget_calculation))
    notifications = NotificationController(notification_service)
    if not expenses.list_categories():
        for name in DEFAULT_CATEGORIES:
            expenses.add_category(name)

    # Views.
    return App(repos, budget_calculation, auth, appointments, tasks, goals, events, budgets, expenses, dashboard,
               notifications, LoginView(auth), AppointmentView(appointments), TaskView(tasks),
               GoalView(goals), EventView(events), BudgetView(budgets, expenses),
               DashboardView(dashboard, expenses), NotificationView(notifications),
               ProfileView(auth))


def run_demo(app: App) -> None:
    """A short automatic run through the real controllers (AT-10-02 budget alerts)."""
    user = app.auth.register("demo@mail.com", "Pass123!")
    food = app.expenses.add_category("Food").category_id
    status = app.budgets.create_budget(user.user_id, 5000, 80,
                                       date(2026, 12, 1), date(2026, 12, 31), category_id=food)
    print(app.budget_view.render([status]))
    for amount in (3000, 1000, 1200):
        app.expenses.add_expense(user.user_id, amount, date(2026, 12, 2), food)
    print(app.budget_view.render([app.budgets.get_status(user.user_id, status.budget_id)]))
    print(app.notification_view.render(app.notifications.list_due(user.user_id)))
    _, error = app.budget_view.attempt(app.budgets.create_budget, user.user_id, 100, 150,
                                       category_id=food)
    print(error)


def main() -> None:
    """python -m src.main            : the desktop application (data saved in data/)
    python -m src.main --console  : the same application in the terminal
    python -m src.main --demo     : a short automatic demo with temporary data"""
    if "--demo" in sys.argv:
        print("Personal Assistant - demo (temporary data)")
        run_demo(build_app())
        return
    app = build_app(DATA_DIR)
    if "--console" in sys.argv:
        app.console().run()
        return
    try:
        window = app.gui()
    except Exception as exc:      # ImportError: no Tkinter; TclError: no screen to show it on
        print(f"The desktop window cannot open here ({exc}). Starting the console version.")
        app.console().run()
        return
    window.mainloop()


if __name__ == "__main__":
    main()
