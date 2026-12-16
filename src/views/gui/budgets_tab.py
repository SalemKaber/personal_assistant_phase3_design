from tkinter import ttk

from ...controllers.budget_controller import BudgetController
from ...controllers.expense_controller import ExpenseController
from ...models.alert_type import AlertType
from .base_tab import BaseTab
from .dialogs import Field


class BudgetsTab(BaseTab):
    """UC-09, UC-10, UC-11: budgets with remaining amount, expenses and alerts."""

    title = "Budgets & Expenses"
    ALERTS = {AlertType.NONE: "OK", AlertType.THRESHOLD_REACHED: "Threshold reached",
              AlertType.BUDGET_EXCEEDED: "Exceeded"}
    LIMITS = ("Period", "Category", "Period and category")

    def __init__(self, master, user_id, dialogs, budgets: BudgetController,
                 expenses: ExpenseController):
        super().__init__(master, user_id, dialogs)
        self._budgets = budgets
        self._expenses = expenses
        top = ttk.LabelFrame(self, text="Budgets", padding=8)
        top.pack(fill="both", expand=True)
        self._budget_table = self.make_table(top, [
            ("id", "#", 40), ("amount", "Amount", 90), ("limit", "Limited to", 280),
            ("threshold", "Alert at", 70), ("spent", "Spent", 90), ("remaining", "Remaining", 90),
            ("state", "Status", 130)], height=6)
        self._budget_table.tag_configure("Threshold reached", background="#fff4d6")
        self._budget_table.tag_configure("Exceeded", background="#fde2e1")
        self.make_buttons(top, [("Add budget", self.add_budget), ("Edit", self.edit_budget),
                                ("Delete", self.delete_budget)])
        bottom = ttk.LabelFrame(self, text="Expenses", padding=8)
        bottom.pack(fill="both", expand=True, pady=(10, 0))
        self._expense_table = self.make_table(bottom, [
            ("date", "Date", 110), ("amount", "Amount", 90), ("category", "Category", 150),
            ("description", "Description", 400)], height=7)
        self.make_buttons(bottom, [("Add expense", self.add_expense), ("Edit", self.edit_expense),
                                   ("Delete", self.delete_expense),
                                   ("Add category", self.add_category)])

    # ---- Helpers ----
    def _categories(self):
        return self._expenses.list_categories()

    def _category_name(self, category_id) -> str:
        return next((c.name for c in self._categories() if c.category_id == category_id), "-")

    def _category_id(self, name: str | None):
        return next((c.category_id for c in self._categories() if c.name == name), None)

    def refresh(self) -> None:
        def budget_row(b):
            status = self._budgets.get_status(self.user_id, b.budget_id)
            limits = [f"{b.period_start} to {b.period_end}"] if b.period_start else []
            if b.category_id is not None:
                limits.append(self._category_name(b.category_id))
            return (b.budget_id, f"{b.amount:.2f}", ", ".join(limits), f"{b.threshold_percent}%",
                    f"{status.total_spent:.2f}", f"{status.remaining:.2f}", self.ALERTS[status.alert])
        budgets = self._budgets.get_user_budgets(self.user_id)
        self.fill(self._budget_table, budgets, budget_row,
                  tag=lambda b: self.ALERTS[self._budgets.get_status(self.user_id, b.budget_id).alert])
        self.fill(self._expense_table, self._expenses.list_expenses(self.user_id),
                  lambda e: (e.date, f"{e.amount:.2f}", self._category_name(e.category_id),
                             e.description or ""))

    def _show_alerts(self, statuses) -> None:
        """FR-10: new in-app alerts pop up as soon as they are created."""
        alerts = [s.notification.display_text() for s in statuses if s.notification is not None]
        if alerts:
            self.dialogs.warning("\n".join(alerts))

    # ---- Budgets ----
    def _budget_fields(self):
        names = [c.name for c in self._categories()]
        return [Field("amount", "Amount", "number"),
                Field("threshold_percent", "Alert threshold % (1-100)", "int"),
                Field("limit", "Limit by", "choice", self.LIMITS),
                Field("period_start", "Start date (for a period)", "date", optional=True),
                Field("period_end", "End date (for a period)", "date", optional=True),
                Field("category", "Category (for a category)", "choice", names, optional=True)]

    def _budget_arguments(self, values: dict) -> dict:
        limit = values.pop("limit")
        category = values.pop("category")
        if limit == "Category":
            values["period_start"] = values["period_end"] = None
        values["category_id"] = None if limit == "Period" else self._category_id(category)
        if limit != "Period" and values["category_id"] is None:
            raise ValueError("Please choose a category.")
        return values

    def add_budget(self) -> None:
        status = self.form_until_valid(
            "Add budget", self._budget_fields(), {"threshold_percent": 80},
            lambda v: self._budgets.create_budget(self.user_id, **self._budget_arguments(dict(v))))
        if status:
            self._show_alerts([status])
            self.refresh()

    def edit_budget(self) -> None:
        budget = self.selected(self._budget_table, "a budget")
        if budget is None:
            return
        limit = ("Period and category" if budget.period_start and budget.category_id is not None
                 else "Period" if budget.period_start else "Category")
        initial = {"amount": budget.amount, "threshold_percent": budget.threshold_percent,
                   "limit": limit, "period_start": budget.period_start,
                   "period_end": budget.period_end,
                   "category": self._category_name(budget.category_id)
                   if budget.category_id is not None else None}
        status = self.form_until_valid(
            "Edit budget", self._budget_fields(), initial,
            lambda v: self._budgets.edit_budget(self.user_id, budget.budget_id,
                                                **self._budget_arguments(dict(v))))
        if status:
            self._show_alerts([status])
            self.refresh()

    def delete_budget(self) -> None:
        budget = self.selected(self._budget_table, "a budget")
        if budget and self.dialogs.confirm("Delete this budget? Its expenses are kept."):
            self._budgets.delete_budget(self.user_id, budget.budget_id)
            self.refresh()

    # ---- Expenses ----
    def _expense_fields(self):
        return [Field("amount", "Amount", "number"), Field("day", "Date", "date"),
                Field("category", "Category", "choice", [c.name for c in self._categories()]),
                Field("description", "Description", optional=True)]

    def _expense_arguments(self, values: dict) -> dict:
        values["category_id"] = self._category_id(values.pop("category"))
        return values

    def add_expense(self) -> None:
        result = self.form_until_valid(
            "Add expense", self._expense_fields(), None,
            lambda v: self._expenses.add_expense(self.user_id, **self._expense_arguments(dict(v))))
        if result:
            self._show_alerts(result.budgets)
            self.refresh()

    def edit_expense(self) -> None:
        expense = self.selected(self._expense_table, "an expense")
        if expense is None:
            return
        initial = {"amount": expense.amount, "day": expense.date,
                   "category": self._category_name(expense.category_id),
                   "description": expense.description}
        result = self.form_until_valid(
            "Edit expense", self._expense_fields(), initial,
            lambda v: self._expenses.edit_expense(self.user_id, expense.expense_id,
                                                  **self._expense_arguments(dict(v))))
        if result:
            self._show_alerts(result.budgets)
            self.refresh()

    def delete_expense(self) -> None:
        expense = self.selected(self._expense_table, "an expense")
        if expense and self.dialogs.confirm("Delete this expense?"):
            self._expenses.delete_expense(self.user_id, expense.expense_id)
            self.refresh()

    def add_category(self) -> None:
        if self.form_until_valid("Add category", [Field("name", "Name")], None,
                                 lambda v: self._expenses.add_category(v["name"])):
            self.refresh()
