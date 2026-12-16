"""Acceptance tests from Phase 2, Section 10, run through the controllers (as the UI does).

Each test is named after its Test ID. Data is kept in memory; test_persistence checks
the JSON files separately.
"""
import tempfile
import unittest
from datetime import date, datetime, time, timedelta
from pathlib import Path

from src.main import build_app
from src.models.alert_type import AlertType

DAY = date(2026, 11, 30)


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.app = build_app()
        self.user = self.app.auth.register("sara@mail.com", "Pass123!")
        self.uid = self.user.user_id
        self.food = self.app.expenses.add_category("Food").category_id
        self.other = self.app.expenses.add_category("Transport").category_id

    # ---- FR-01, FR-02 ----
    def test_AT_01_01_register_with_salted_hash(self):
        user = self.app.auth.register("newuser@mail.com", "Pass123!")
        self.assertNotIn("Pass123!", user.password_hash)
        self.assertTrue(user.password_hash.startswith("pbkdf2_sha256$"))
        self.assertIsNotNone(self.app.auth.login("newuser@mail.com", "Pass123!"))

    def test_AT_01_02_email_unique_ignoring_case(self):
        with self.assertRaisesRegex(ValueError, "This email is already registered. "
                                                "Please log in or use another email."):
            self.app.auth.register("Sara@mail.com", "Pass123!")

    def test_AT_01_03_wrong_password_general_message(self):
        self.assertIsNone(self.app.auth.login("sara@mail.com", "Wrong123!"))
        self.assertIsNone(self.app.auth.login("nobody@mail.com", "Pass123!"))
        self.assertEqual(self.app.login_view.render(None), "Error: Email or password is incorrect")

    def test_AT_01_04_login_ignoring_case(self):
        self.assertEqual(self.app.auth.login("SARA@mail.com", "Pass123!").user_id, self.uid)

    def test_AT_02_01_profile_and_password(self):
        self.app.auth.register("userb@mail.com", "Pass123!")
        with self.assertRaises(ValueError):
            self.app.auth.update_profile(self.uid, "USERB@mail.com", True)
        self.app.auth.update_profile(self.uid, "sara@mail.com", False)
        self.assertFalse(self.app.auth.get_user(self.uid).notifications_enabled)
        self.assertFalse(self.app.auth.change_password(self.uid, "Wrong123!", "NewPass99"))
        self.assertTrue(self.app.auth.change_password(self.uid, "Pass123!", "NewPass99"))
        self.assertIsNotNone(self.app.auth.login("sara@mail.com", "NewPass99"))

    # ---- FR-03, FR-04 ----
    def test_AT_03_01_appointment_crud(self):
        result = self.app.appointments.create_appointment(self.uid, "CS Lecture", DAY, time(10),
                                                          time(11), "Hall 2")
        self.assertTrue(result.saved)
        with self.assertRaises(ValueError):
            self.app.appointments.create_appointment(self.uid, "Bad", DAY, time(14), time(13))
        appointment_id = result.appointment.appointment_id
        self.assertTrue(self.app.appointments.update_appointment(
            self.uid, appointment_id, "CS Lecture", DAY, time(10), time(11), "Hall 3").saved)
        self.assertEqual(self.app.appointments.list_appointments(self.uid)[0].notes, "Hall 3")
        self.assertTrue(self.app.appointments.delete_appointment(self.uid, appointment_id))
        self.assertEqual(self.app.appointments.list_appointments(self.uid), [])

    def test_AT_04_01_back_to_back_is_not_a_conflict(self):
        self.app.appointments.create_appointment(self.uid, "Lab", DAY, time(10), time(11))
        result = self.app.appointments.create_appointment(self.uid, "Meeting", DAY, time(11),
                                                          time(12))
        self.assertTrue(result.saved)
        self.assertEqual(result.conflicts, [])

    def test_AT_04_02_conflict_change_or_save_anyway(self):
        self.app.appointments.create_appointment(self.uid, "Lab", DAY, time(10), time(11))
        first = self.app.appointments.create_appointment(self.uid, "Study", DAY, time(10, 30),
                                                         time(11, 30))
        self.assertFalse(first.saved)                                   # Change appointment
        self.assertEqual([a.title for a in first.conflicts], ["Lab"])
        self.assertEqual(len(self.app.appointments.list_appointments(self.uid)), 1)
        second = self.app.appointments.create_appointment(self.uid, "Study", DAY, time(10, 30),
                                                          time(11, 30), save_anyway=True)
        self.assertTrue(second.saved)                                   # Save anyway
        self.assertEqual(len(self.app.appointments.list_appointments(self.uid)), 2)

    def test_AT_04_03_edit_has_no_self_conflict(self):
        lab = self.app.appointments.create_appointment(self.uid, "Lab", DAY, time(10),
                                                       time(11)).appointment
        result = self.app.appointments.update_appointment(self.uid, lab.appointment_id, "Lab",
                                                          DAY, time(10, 15), time(11))
        self.assertTrue(result.saved)
        self.assertEqual(self.app.appointments.list_appointments(self.uid)[0].start_time,
                         time(10, 15))

    # ---- FR-05, FR-06 ----
    def test_AT_05_01_task_priority_and_status(self):
        task = self.app.tasks.create_task(self.uid, "Study Java", date(2026, 12, 5), "High")
        self.assertEqual((task.priority, task.status), ("High", "Pending"))
        for status in ("In Progress", "Completed"):
            self.assertTrue(self.app.tasks.update_status(self.uid, task.task_id, status))
            self.assertEqual(self.app.tasks.list_tasks(self.uid)[0].status, status)
        self.assertIn("[x]", self.app.task_view.render(self.app.tasks.list_tasks(self.uid)))

    def test_AT_06_01_goal_progress(self):
        goal = self.app.goals.create_goal(self.uid, "Learn Cloud Computing", date(2026, 12, 30))
        self.app.goals.record_progress(self.uid, goal.goal_id, "Completed the basic AWS lessons.")
        self.assertEqual([u.description for u in
                          self.app.goals.list_progress(self.uid, goal.goal_id)],
                         ["Completed the basic AWS lessons."])
        self.assertTrue(self.app.goals.update_goal(self.uid, goal.goal_id, "Learn AWS",
                                                   date(2026, 12, 31)))
        self.assertEqual(self.app.goals.list_goals(self.uid)[0].title, "Learn AWS")
        self.assertTrue(self.app.goals.delete_goal(self.uid, goal.goal_id))
        self.assertEqual(self.app.goals.list_goals(self.uid), [])
        self.assertEqual(self.app.repositories.progress_updates.list_by_goal(goal.goal_id), [])

    # ---- FR-07 ----
    def test_AT_07_01_events_and_reminders(self):
        remind_at = datetime(2026, 12, 16, 9)
        event = self.app.events.create_event(self.uid, "Project Demo", date(2026, 12, 16),
                                             time(10), "", remind_at)
        due = self.app.notifications.list_due(self.uid, datetime(2026, 12, 16, 9, 30))
        self.assertEqual([n.display_text() for n in due],
                         ["Reminder (2026-12-16 09:00): Project Demo"])
        self.assertTrue(self.app.events.update_event(self.uid, event.event_id, "Final Demo",
                                                     date(2026, 12, 16), time(11)))
        self.assertEqual(self.app.events.list_events(self.uid)[0].title, "Final Demo")
        self.app.auth.update_profile(self.uid, "sara@mail.com", False)  # notifications off
        self.app.events.update_event(self.uid, event.event_id, "Final Demo",
                                     date(2026, 12, 16), time(11), "", remind_at)
        self.assertEqual(self.app.notifications.list_due(self.uid, datetime(2026, 12, 17)), [])
        self.assertTrue(self.app.events.delete_event(self.uid, event.event_id))
        self.assertEqual(self.app.events.list_events(self.uid), [])

    # ---- FR-08, FR-09, FR-10 ----
    def test_AT_08_01_budget_definition(self):
        status = self.app.budgets.create_budget(self.uid, 5000, 80, date(2026, 12, 1),
                                                date(2026, 12, 31), self.food)
        self.assertEqual(status.remaining, 5000)
        for bad in ((0, 80), (-1, 80), (5000, 150)):
            with self.assertRaises(ValueError):
                self.app.budgets.create_budget(self.uid, *bad, category_id=self.food)
        with self.assertRaises(ValueError):
            self.app.budgets.create_budget(self.uid, 5000, 80)

    def test_AT_09_01_expense_crud(self):
        result = self.app.expenses.add_expense(self.uid, 300, date(2026, 12, 2), self.food,
                                               "Lunch")
        expense_id = result.expense.expense_id
        self.app.expenses.edit_expense(self.uid, expense_id, 350, date(2026, 12, 2), self.food,
                                       "Lunch")
        self.assertEqual(self.app.expenses.list_expenses(self.uid)[0].amount, 350)
        for bad in (0, None):
            with self.assertRaises(ValueError):
                self.app.expenses.add_expense(self.uid, bad, date(2026, 12, 2), self.food)
        self.assertTrue(self.app.expenses.delete_expense(self.uid, expense_id))
        self.assertEqual(self.app.expenses.list_expenses(self.uid), [])

    def test_AT_10_01_total_and_remaining(self):
        budget = self.app.budgets.create_budget(self.uid, 5000, 80, date(2026, 12, 1),
                                                date(2026, 12, 31), self.food)
        for amount, category in ((1000, self.food), (500, self.food), (700, self.other)):
            self.app.expenses.add_expense(self.uid, amount, date(2026, 12, 5), category)
        status = self.app.budgets.get_status(self.uid, budget.budget_id)
        self.assertEqual((status.total_spent, status.remaining), (1500, 3500))

    def test_AT_10_02_threshold_and_exceeded_alerts(self):
        self.app.budgets.create_budget(self.uid, 5000, 80, category_id=self.food)
        add = lambda amount: self.app.expenses.add_expense(self.uid, amount, date(2026, 12, 2),
                                                           self.food).budgets[0]
        self.assertEqual(add(3999).alert, AlertType.NONE)
        threshold = add(1)                                              # total 4000
        self.assertEqual(threshold.alert, AlertType.THRESHOLD_REACHED)
        self.assertIsNotNone(threshold.notification)
        self.assertIsNone(add(100).notification)                        # no duplicate
        self.assertEqual(add(1100).alert, AlertType.BUDGET_EXCEEDED)     # total 5200
        self.assertEqual(len(self.app.notifications.list_due(self.uid)), 2)

    # ---- FR-11 ----
    def test_AT_11_01_dashboard_and_filters(self):
        today = date(2026, 12, 10)
        self.app.appointments.create_appointment(self.uid, "Lab", date(2026, 12, 11), time(10),
                                                 time(11))
        self.app.appointments.create_appointment(self.uid, "Old", date(2026, 12, 1), time(10),
                                                 time(11))
        task = self.app.tasks.create_task(self.uid, "Study", date(2026, 12, 12), "High")
        done = self.app.tasks.create_task(self.uid, "Done", date(2026, 12, 12), "Low")
        self.app.tasks.update_status(self.uid, done.task_id, "Completed")
        active = self.app.goals.create_goal(self.uid, "Active goal", date(2026, 12, 20))
        finished = self.app.goals.create_goal(self.uid, "Finished goal", date(2026, 12, 25))
        self.app.goals.set_completed(self.uid, finished.goal_id, True)
        budget = self.app.budgets.create_budget(self.uid, 1000, 80, category_id=self.food)
        self.app.expenses.add_expense(self.uid, 200, date(2026, 12, 9), self.food)
        self.app.expenses.add_expense(self.uid, 50, date(2026, 12, 2), self.other)

        dashboard = self.app.dashboard.get_dashboard(self.uid, today)
        self.assertEqual([a.title for a in dashboard.upcoming_appointments], ["Lab"])
        self.assertEqual([t.title for t in dashboard.pending_tasks], [task.title])
        self.assertEqual([g.title for g in dashboard.active_goals], [active.title])
        self.assertEqual(dashboard.financial_summary.total_expenses, 250)   # current month
        self.assertEqual(dashboard.budget_statuses[0].remaining, 800)

        completed = self.app.dashboard.filter_goals(self.uid, "Completed")
        self.assertEqual([g.title for g in completed], ["Finished goal"])
        week = self.app.dashboard.financial_summary(self.uid, *self.app.dashboard.week_range(today))
        self.assertEqual(week.total_expenses, 200)                        # 2026-12-07..13
        by_category = self.app.dashboard.financial_summary(self.uid, date(2026, 12, 1),
                                                           date(2026, 12, 31), self.food)
        self.assertEqual((by_category.total_expenses, by_category.remaining_budget), (200, 800))
        by_budget = self.app.dashboard.financial_summary(self.uid, date(2026, 12, 1),
                                                         date(2026, 12, 31),
                                                         budget_id=budget.budget_id)
        self.assertEqual(by_budget.total_expenses, 200)
        with self.assertRaises(ValueError):                              # invalid range (E1)
            self.app.dashboard.financial_summary(self.uid, date(2026, 12, 31), date(2026, 12, 1))

    # ---- NFR-03 ----
    def test_NFR_03_users_see_only_their_records(self):
        other = self.app.auth.register("other@mail.com", "Pass123!").user_id
        task = self.app.tasks.create_task(self.uid, "Mine", date(2026, 12, 5), "Low")
        self.assertEqual(self.app.tasks.list_tasks(other), [])
        self.assertFalse(self.app.tasks.update_status(other, task.task_id, "Completed"))
        self.assertFalse(self.app.tasks.delete_task(other, task.task_id))
        self.assertEqual(self.app.tasks.list_tasks(self.uid)[0].status, "Pending")


class PersistenceTests(unittest.TestCase):
    def test_data_is_saved_and_loaded_from_json(self):
        with tempfile.TemporaryDirectory() as folder:
            app = build_app(Path(folder))
            user = app.auth.register("sara@mail.com", "Pass123!")
            food = app.expenses.add_category("Food").category_id
            app.tasks.create_task(user.user_id, "Study", date(2026, 12, 5), "High")
            app.appointments.create_appointment(user.user_id, "Lab", DAY, time(10), time(11))
            app.events.create_event(user.user_id, "Demo", date(2026, 12, 16), time(10), "",
                                    datetime(2026, 12, 16, 9))
            app.budgets.create_budget(user.user_id, 100, 80, category_id=food)
            app.expenses.add_expense(user.user_id, 120, date(2026, 12, 2), food)

            again = build_app(Path(folder))                  # a new run reads the files
            same = again.auth.login("sara@mail.com", "Pass123!")
            self.assertEqual(same.user_id, user.user_id)
            self.assertEqual(again.tasks.list_tasks(user.user_id)[0].title, "Study")
            self.assertEqual(len(again.appointments.list_appointments(user.user_id)), 1)
            self.assertEqual(again.expenses.list_expenses(user.user_id)[0].amount, 120)
            kinds = sorted(type(n).__name__
                           for n in again.repositories.notifications.list_by_user(user.user_id))
            self.assertEqual(kinds, ["BudgetAlert", "EventReminder"])   # subclasses rebuilt
            next_expense = again.expenses.add_expense(user.user_id, 1, date(2026, 12, 3), food)
            self.assertEqual(next_expense.expense.expense_id, 2)       # IDs continue


if __name__ == "__main__":
    unittest.main()
