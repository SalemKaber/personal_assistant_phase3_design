import unittest
from datetime import date, datetime, time
from src.models.budget import Budget
from src.models.event import Event
from src.models.expense import Expense
from src.models.task import Task
from src.models.user import User
from src.models.appointment import Appointment
from src.models.notification import Notification
from src.models.event_reminder import EventReminder
from src.models.budget_alert import BudgetAlert
from src.models.alert_type import AlertType
from src.models.budget_calculator import BudgetCalculator
from src.services.budget_service import BudgetService
from src.services.notification_service import NotificationService
from src.services.budget_calculation_service import BudgetCalculationService


class Fake:
    def __init__(self, key, *items):
        self.key, self.d = key, {getattr(i, key): i for i in items}
    def get_by_id(self, i): return self.d.get(i)
    def save(self, e): self.d[getattr(e, self.key)] = e
    def list_by_user(self, u): return [e for e in self.d.values() if e.user_id == u]
    def list_for_period(self, u, s, e, c=None):
        return [x for x in self.list_by_user(u) if s <= x.date <= e and c in (None, x.category_id)]
    def next_id(self): return len(self.d) + 1


class DesignTests(unittest.TestCase):
    def test_budget_ownership(self):
        from src.repositories.memory import (InMemoryBudgetRepository, InMemoryExpenseRepository,
                                             InMemoryNotificationRepository, InMemoryUserRepository)
        users = InMemoryUserRepository()
        users.save(User("A", "a@mail.com", "hash"))
        budgets = InMemoryBudgetRepository()
        calculation = BudgetCalculationService(
            budgets, InMemoryExpenseRepository(), BudgetCalculator(),
            NotificationService(InMemoryNotificationRepository(), users))
        service = BudgetService(budgets, calculation)
        status = service.create_budget("A", 100, 80, category_id=1)     # UC-09 + UC-11
        self.assertEqual((status.total_spent, status.remaining), (0, 100))
        self.assertIsNone(service.get_budget("B", status.budget_id))      # NFR-03
        self.assertIsNone(service.edit_budget("B", status.budget_id, 10, 80, category_id=1))
        self.assertFalse(service.delete_budget("B", status.budget_id))
        with self.assertRaises(ValueError):                              # nothing changes
            service.edit_budget("A", status.budget_id, 100, 150, category_id=1)
        self.assertEqual(service.get_budget("A", status.budget_id).threshold_percent, 80)
        self.assertEqual(service.edit_budget("A", status.budget_id, 200, 80,
                                             category_id=1).remaining, 200)
        self.assertTrue(service.delete_budget("A", status.budget_id))

    def test_controllers_match_services(self):
        import importlib, inspect
        for name in ("appointment", "auth", "budget", "dashboard", "event", "expense",
                     "goal", "notification", "task"):
            ctrl_mod = importlib.import_module(f"src.controllers.{name}_controller")
            svc_mod = importlib.import_module(f"src.services.{name}_service")
            ctrl = next(c for n, c in vars(ctrl_mod).items() if n.endswith("Controller"))
            svc = next(c for n, c in vars(svc_mod).items()
                       if n.endswith("Service") and c.__module__ == svc_mod.__name__)
            for method, func in vars(ctrl).items():
                if method.startswith("_"):
                    continue
                self.assertTrue(hasattr(svc, method), f"{svc.__name__}.{method}")
                params = lambda f: [p for p in inspect.signature(f).parameters if p != "self"]
                self.assertEqual(params(func), params(getattr(svc, method)),
                                 f"{ctrl.__name__}.{method}")

    def test_period_or_category_required(self):
        with self.assertRaises(ValueError):                         # UC-09 E2
            Budget(1, "A", 100, 80)
        self.assertTrue(Budget(1, "A", 100, 80, date(2026, 12, 1), date(2026, 12, 31)).is_valid())
        for amount, threshold in ((0, 80), (-5, 80), (5000, 150)):  # AT-08-01 steps 3-4
            with self.assertRaises(ValueError):
                Budget(1, "A", amount, threshold, category_id=1)

    def test_alerts_AT_10_02(self):
        budgets = Fake("budget_id", Budget(1, "A", 5000, 80, category_id=1))
        expenses, user = Fake("expense_id"), User("A", "a@mail.com", "hash")
        notes = Fake("notification_id")
        service = BudgetCalculationService(budgets, expenses, BudgetCalculator(),
                                           NotificationService(notes, Fake("user_id", user)))
        def add(i, amount):
            expense = Expense(i, "A", amount, date(2026, 12, 2), 1)
            expenses.save(expense)
            return service.recalculate_for_expense(expense)[0]
        self.assertEqual(add(1, 3999).alert.value, "none")
        self.assertEqual(add(2, 1).alert.value, "threshold_reached")
        self.assertIsNone(service.calculate_budget("A", 1).notification)  # no duplicate
        self.assertEqual(add(3, 1200).alert.value, "budget_exceeded")
        self.assertEqual(len(notes.d), 2)
        user.notifications_enabled = False
        budgets.d[1].edit(6000, 80, category_id=1)
        self.assertIsNone(service.calculate_budget("A", 1).notification)

    def test_budget_owner_is_read_only(self):
        budget = Budget(1, "A", 100, 80, category_id=1)
        with self.assertRaises(AttributeError):
            budget.user_id = "B"

    def test_reminders(self):
        repo, user = Fake("notification_id"), User("A", "a@mail.com", "hash")
        repo.delete = repo.d.pop
        service = NotificationService(repo, Fake("user_id", user))
        event = Event(7, "A", "Demo", date(2026, 12, 16), time(10))
        self.assertIsNotNone(service.schedule_reminder(event, datetime(2026, 12, 16, 9)))
        service.cancel_reminders("A", 7)
        self.assertEqual(repo.d, {})
        user.notifications_enabled = False
        self.assertIsNone(service.schedule_reminder(event, datetime(2026, 12, 16, 9)))

    def test_task_status(self):
        task = Task("1", "A", "x", date(2026, 12, 5), "High")
        with self.assertRaises(ValueError):
            task.update_status("Done")
        self.assertEqual(task.status, "Pending")

    def test_notification_oop(self):
        now = datetime(2026, 12, 16, 9)
        with self.assertRaises(TypeError):          # Abstraction: base class is abstract
            Notification(1, "A", "x", True, now, now)
        reminder = EventReminder(1, "A", "Demo", True, now, now, event_id=7)
        alert = BudgetAlert(2, "A", "Spent: 5200", True, now, now, budget_id=1,
                            alert_type=AlertType.BUDGET_EXCEEDED,
                            budget_amount=5000, threshold_percent=80)
        # Polymorphism: same call, different text per subclass.
        texts = [n.display_text() for n in (reminder, alert)]
        self.assertEqual(texts, ["Reminder (2026-12-16 09:00): Demo",
                                 "Budget exceeded: Spent: 5200"])
        # Encapsulation: owner and read state change only through methods.
        with self.assertRaises(AttributeError):
            reminder.user_id = "B"
        with self.assertRaises(AttributeError):
            reminder.is_read = True
        self.assertTrue(reminder.is_due(now))
        reminder.mark_read()
        self.assertFalse(reminder.is_due(now))
        with self.assertRaises(ValueError):
            BudgetAlert(3, "A", "x", True, now, now, budget_id=1, alert_type=AlertType.NONE,
                        budget_amount=1, threshold_percent=80)

    def test_user_encapsulation(self):
        user = User.create("A", "  Sara@Mail.com ", "Pass123!")
        self.assertEqual(user.email, "sara@mail.com")              # FR-01: ignore case
        self.assertNotIn("Pass123!", user.password_hash)           # NFR-02: never plain text
        self.assertTrue(user.check_password("Pass123!"))
        self.assertFalse(user.check_password("Wrong123!"))
        other = User.create("B", "b@mail.com", "Pass123!")
        self.assertNotEqual(user.password_hash, other.password_hash)  # salted
        user.set_password("NewPass99")
        self.assertTrue(user.check_password("NewPass99"))
        with self.assertRaises(AttributeError):
            user.password_hash = "x"
        with self.assertRaises(AttributeError):
            user.user_id = "B"
        with self.assertRaises(ValueError):
            user.email = "not-an-email"
        with self.assertRaises(ValueError):
            User.create("C", "c@mail.com", "short")
        self.assertNotIn("pbkdf2", repr(user))

    def test_appointment_rules_AT_03_04(self):
        day = date(2026, 11, 30)
        lab = Appointment("1", "A", "Lab", day, time(10), time(11))
        meeting = Appointment("2", "A", "Meeting", day, time(11), time(12))
        study = Appointment("3", "A", "Study", day, time(10, 30), time(11, 30))
        self.assertFalse(meeting.overlaps(lab))                    # AT-04-01 back-to-back
        self.assertTrue(study.overlaps(lab))                       # AT-04-02 overlap
        edited = Appointment("1", "A", "Lab", day, time(10, 15), time(11))
        self.assertFalse(edited.overlaps(lab))                     # AT-04-03 no self-conflict
        other_user = Appointment("4", "B", "Study", day, time(10, 30), time(11, 30))
        self.assertFalse(other_user.overlaps(lab))                 # NFR-03 isolation
        with self.assertRaises(ValueError):                        # AT-03-01 step 2
            Appointment("5", "A", "Bad", day, time(14), time(13))
        with self.assertRaises(ValueError):
            Appointment("6", "A", "  ", day, time(9), time(10))
        lab.reschedule(day, time(12), time(13))                    # move as a whole
        self.assertEqual((lab.start_time, lab.end_time), (time(12), time(13)))
        with self.assertRaises(AttributeError):
            lab.start_time = time(15)

    def test_models_AT_05_09(self):
        task = Task("1", "A", "Study Java", date(2026, 12, 5), "High")
        self.assertEqual(task.status, "Pending")                    # AT-05-01
        for status in ("In Progress", "Completed", "Pending"):      # any direction
            task.update_status(status)
        with self.assertRaises(ValueError):
            task.priority = "Urgent"
        expense = Expense(1, "A", 300, date(2026, 12, 2), 1, "Lunch")  # AT-09-01
        expense.edit(350, date(2026, 12, 2), 1, "Lunch")
        self.assertEqual(expense.amount, 350)
        for bad in (0, -1, None):
            with self.assertRaises(ValueError):
                Expense(2, "A", bad, date(2026, 12, 2), 1)
        with self.assertRaises(AttributeError):
            expense.amount = 1

    def test_owned_entity_inheritance(self):
        # Inheritance + polymorphism: every record answers the same ownership question.
        day = date(2026, 12, 2)
        records = [Task("1", "A", "x", day, "Low"), Expense(1, "A", 10, day, 1),
                   Budget(1, "A", 100, 80, category_id=1), Event(1, "A", "Demo", day, time(10)),
                   Appointment("1", "A", "Lab", day, time(10), time(11))]
        self.assertTrue(all(r.is_owned_by("A") and not r.is_owned_by("B") for r in records))
        self.assertEqual([r.entity_id for r in records], ["1", 1, 1, 1, "1"])
        self.assertEqual(Task("1", "A", "x", day, "Low"), records[0])  # same record = same ID

    def test_in_memory_repositories_match_protocols(self):
        import inspect
        from src.repositories import interfaces, memory
        names = ["User", "Appointment", "Task", "Goal", "ProgressUpdate", "Event",
                 "Notification", "Budget", "Expense", "Category"]
        for name in names:
            protocol = getattr(interfaces, f"{name}Repository")
            concrete = getattr(memory, f"InMemory{name}Repository")
            needed = {n for c in protocol.__mro__ if c.__module__ == interfaces.__name__
                      for n, v in vars(c).items() if inspect.isfunction(v) and not n.startswith("_")}
            missing = {n for n in needed if not callable(getattr(concrete, n, None))}
            self.assertEqual(missing, set(), concrete.__name__)

    def test_in_memory_end_to_end_AT_10_01(self):
        from src.repositories.memory import (InMemoryBudgetRepository, InMemoryExpenseRepository,
                                             InMemoryNotificationRepository, InMemoryUserRepository,
                                             InMemoryAppointmentRepository)
        users, budgets, expenses = (InMemoryUserRepository(), InMemoryBudgetRepository(),
                                    InMemoryExpenseRepository())
        users.save(User("A", "a@mail.com", "hash"))
        self.assertIsNotNone(users.get_by_email(User.normalize_email(" A@Mail.com ")))
        budgets.save(Budget(budgets.next_id(), "A", 5000, 80, date(2026, 12, 1),
                            date(2026, 12, 31), category_id=1))
        for amount, category in ((1000, 1), (500, 1), (700, 2)):
            expenses.save(Expense(expenses.next_id(), "A", amount, date(2026, 12, 5), category))
        service = BudgetCalculationService(budgets, expenses, BudgetCalculator(),
                                           NotificationService(InMemoryNotificationRepository(), users))
        status = service.calculate_budget("A", 1)
        self.assertEqual((status.total_spent, status.remaining), (1500, 3500))
        self.assertIsNone(service.calculate_budget("B", 1))             # not the owner
        appointments = InMemoryAppointmentRepository()
        lab = Appointment("1", "A", "Lab", date(2026, 11, 30), time(10), time(11))
        appointments.save(lab)
        edit = Appointment("1", "A", "Lab", date(2026, 11, 30), time(10, 15), time(11))
        self.assertEqual(appointments.find_overlaps("A", edit, exclude_id="1"), [])
        study = Appointment("2", "A", "Study", date(2026, 11, 30), time(10, 30), time(11, 30))
        self.assertEqual(appointments.find_overlaps("A", study), [lab])

    def test_app_wiring_and_views(self):
        from src.main import build_app
        from src.models.dashboard import Dashboard
        from src.views.base_view import BaseView
        app = build_app()                                   # every layer is created
        views = [v for v in vars(app).values() if isinstance(v, BaseView)]
        self.assertEqual(len(views), 9)
        user = User.create("A", "a@mail.com", "Pass123!")
        app.repositories.users.save(user)
        status = app.budgets.create_budget("A", 100, 80, category_id=1)
        self.assertIn("remaining 100.00", app.budget_view.render([status]))
        _, error = app.budget_view.attempt(app.budgets.create_budget, "A", 0, 80, category_id=1)
        self.assertEqual(error, "Error: Budget amount must be greater than zero.")
        task = Task("1", "A", "Study", date(2026, 12, 5), "High")
        self.assertIn("[ ] Study", app.task_view.render([task]))
        self.assertIn("No pending tasks.", app.dashboard_view.render(Dashboard("A")))
        self.assertIn("No new notifications.", app.notification_view.render([]))


if __name__ == "__main__":
    unittest.main()
