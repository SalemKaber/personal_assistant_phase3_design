"""Desktop (Tkinter) interface tests. The dialogs are replaced by prepared answers, so the
tests click buttons and fill forms like a user without real pop-up windows.
Skipped automatically when Tkinter or a screen is not available."""
import unittest
from datetime import date, timedelta

try:
    import tkinter as tk
    _root = tk.Tk()
    _root.destroy()
    GUI_AVAILABLE = True
except Exception:                     # no Tkinter, or no display
    GUI_AVAILABLE = False

from src.main import build_app


class ScriptedDialogs:
    """Answers forms and questions from prepared lists and records every message."""

    def __init__(self, root):
        self.forms, self.answers, self.messages = [], [], []

    def form(self, title, fields, initial=None):
        answer = self.forms.pop(0) if self.forms else None
        return dict(answer) if answer is not None else None     # None = Cancel

    def error(self, message):
        self.messages.append(("error", message))

    def info(self, message):
        self.messages.append(("info", message))

    def warning(self, message):
        self.messages.append(("warning", message))

    def confirm(self, message):
        self.messages.append(("confirm", message))
        return self.answers.pop(0)

    def text(self, title, content):
        self.messages.append(("text", content))


@unittest.skipUnless(GUI_AVAILABLE, "Tkinter or a display is not available")
class GuiTests(unittest.TestCase):
    def setUp(self):
        from src.views.gui.app_window import Controllers, GuiApp
        self.app = build_app()
        a = self.app
        self.window = GuiApp(Controllers(a.auth, a.appointments, a.tasks, a.goals, a.events,
                                         a.budgets, a.expenses, a.dashboard, a.notifications),
                             dialogs_factory=ScriptedDialogs)
        self.dialogs = self.window.dialogs
        self.tomorrow = date.today() + timedelta(days=1)

    def tearDown(self):
        self.window.destroy()

    def login(self):
        self.window.email.set("sara@mail.com")
        self.window.password.set("Pass123!")
        self.window.register()
        self.window.password.set("Pass123!")
        self.window.login()
        self.window.update()
        return {type(t).__name__: t for t in self.window.tabs}

    def table_rows(self, table):
        return [table.item(i, "values") for i in table.get_children()]

    def test_login_register_and_wrong_password(self):
        self.window.email.set("sara@mail.com")
        self.window.password.set("Pass123!")
        self.window.register()
        self.assertEqual(self.window.login_message.cget("text"), "Account created. Please log in.")
        self.window.email.set("SARA@mail.com")
        self.window.password.set("Pass123!")
        self.window.register()
        self.assertIn("already registered", self.window.login_message.cget("text"))
        self.window.password.set("wrong")
        self.window.login()
        self.assertEqual(self.window.login_message.cget("text"), "Email or password is incorrect")
        self.window.password.set("Pass123!")
        self.window.login()
        self.assertEqual(len(self.window.tabs), 8)          # dashboard and the 7 other screens

    def test_tasks_tab(self):
        tasks = self.login()["TasksTab"]
        self.dialogs.forms = [{"title": "", "due_date": self.tomorrow, "priority": "High"},
                              {"title": "Study Java", "due_date": self.tomorrow, "priority": "High"}]
        tasks.add()                                          # empty title: error, form again
        self.assertEqual(self.dialogs.messages[0], ("error", "Title is required."))
        self.assertEqual(self.table_rows(tasks._table)[0][1], "Study Java")
        tasks._table.selection_set(tasks._table.get_children()[0])
        self.dialogs.forms = [{"status": "Completed"}]
        tasks.change_status()
        self.assertEqual(self.table_rows(tasks._table)[0][0], "● Completed")

    def test_appointment_conflict_choices(self):
        tab = self.login()["AppointmentsTab"]
        from datetime import time
        lab = {"title": "Lab", "day": self.tomorrow, "start_time": time(10), "end_time": time(11),
               "notes": None}
        study = dict(lab, title="Study", start_time=time(10, 30), end_time=time(11, 30))
        self.dialogs.forms = [lab]
        tab.add()
        self.dialogs.forms, self.dialogs.answers = [study, None], [False]   # Change, then cancel
        tab.add()
        self.assertEqual(len(tab._table.get_children()), 1)
        self.assertIn("Lab", self.dialogs.messages[-1][1])
        self.dialogs.forms, self.dialogs.answers = [study], [True]          # Save anyway
        tab.add()
        self.assertEqual(len(tab._table.get_children()), 2)

    def test_budget_alerts_and_notifications(self):
        tabs = self.login()
        budgets = tabs["BudgetsTab"]
        self.dialogs.forms = [{"amount": 5000.0, "threshold_percent": 80, "limit": "Category",
                               "period_start": None, "period_end": None, "category": "Food"}]
        budgets.add_budget()
        for amount in (4000.0, 1200.0):
            self.dialogs.forms = [{"amount": amount, "day": date.today(), "category": "Food",
                                   "description": None}]
            budgets.add_expense()
        warnings = [m for kind, m in self.dialogs.messages if kind == "warning"]
        self.assertEqual(warnings, ["Budget threshold reached: Spent: 4000.0, Budget: 5000.0.",
                                    "Budget exceeded: Spent: 5200.0, Budget: 5000.0."])
        self.assertEqual(self.table_rows(budgets._budget_table)[0][-1], "Exceeded")
        notifications = tabs["NotificationsTab"]
        notifications.refresh()
        self.assertEqual(notifications._list.size(), 2)
        self.window.update_badge()
        self.assertEqual(self.window.badge.cget("text"), "2 new notification(s)")
        notifications.mark_all_read()
        self.assertEqual(notifications._list.get(0), "No new notifications.")

    def test_dashboard_profile_goals_events(self):
        tabs = self.login()
        from datetime import time
        self.dialogs.forms = [{"title": "Demo", "event_date": self.tomorrow, "event_time": time(10),
                               "description": None, "remind_minutes": None}]
        tabs["EventsTab"].add()
        self.dialogs.forms = [{"title": "Learn Cloud", "target_date": self.tomorrow}]
        tabs["GoalsTab"].add()
        dashboard = tabs["DashboardTab"]
        dashboard.refresh()
        overview = dashboard._overview.get("1.0", "end")
        self.assertIn("Demo", overview)
        self.assertIn("Learn Cloud", overview)
        dashboard.apply_goal_filter()
        self.assertIn("Learn Cloud", dashboard.goal_result.cget("text"))
        dashboard.period.set("Custom range")
        dashboard.money_from.set("2026-12-31")
        dashboard.money_to.set("2026-12-01")
        dashboard.apply_money_filter()
        self.assertEqual(self.dialogs.messages[-1],
                         ("error", "The end date cannot be before the start date."))
        profile = tabs["ProfileTab"]
        profile.refresh()
        profile.current_password.set("Pass123!")
        profile.new_password.set("NewPass99")
        profile.change_password()
        self.assertEqual(self.dialogs.messages[-1], ("info", "Password changed."))
        self.window.show_login()
        self.window.email.set("sara@mail.com")
        self.window.password.set("NewPass99")
        self.window.login()
        self.assertIsNotNone(self.window.user)


if __name__ == "__main__":
    unittest.main()
