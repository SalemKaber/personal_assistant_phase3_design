import tkinter as tk
from datetime import date
from tkinter import ttk

from ...controllers.dashboard_controller import DashboardController
from ...controllers.expense_controller import ExpenseController
from ..dashboard_view import DashboardView
from .base_tab import BaseTab
from .dialogs import parse


class DashboardTab(BaseTab):
    """UC-12 overview and UC-13 filters. The text uses the same formatting as the
    console dashboard (DashboardView), so both interfaces show the same summary."""

    title = "Dashboard"
    PERIODS = ("This week", "This month", "Custom range")

    def __init__(self, master, user_id, dialogs, controller: DashboardController,
                 expenses: ExpenseController):
        super().__init__(master, user_id, dialogs)
        self._controller = controller
        self._expenses = expenses
        self._formatter = DashboardView(controller)

        self._overview = tk.Text(self, height=19, wrap="word", padx=10, pady=8,
                                 font=("TkDefaultFont", 10), relief="flat", background="#f7f9fc")
        self._overview.pack(fill="both", expand=True)

        filters = ttk.Frame(self)
        filters.pack(fill="x", pady=(10, 0))
        goals = ttk.LabelFrame(filters, text="Goal progress filter", padding=8)
        goals.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.goal_status = tk.StringVar(value="Active")
        self.goal_from, self.goal_to = tk.StringVar(), tk.StringVar()
        self._row(goals, 0, "Status", ttk.Combobox(goals, textvariable=self.goal_status,
                                                   values=("Active", "Completed"),
                                                   state="readonly", width=14))
        self._row(goals, 1, "Target from", ttk.Entry(goals, textvariable=self.goal_from, width=16))
        self._row(goals, 2, "Target to", ttk.Entry(goals, textvariable=self.goal_to, width=16))
        ttk.Button(goals, text="Apply", command=self.apply_goal_filter).grid(row=3, column=1, sticky="w")
        self.goal_result = ttk.Label(goals, text="", justify="left")
        self.goal_result.grid(row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))

        money = ttk.LabelFrame(filters, text="Financial summary filter", padding=8)
        money.pack(side="left", fill="both", expand=True)
        self.period = tk.StringVar(value="This month")
        self.money_from, self.money_to = tk.StringVar(), tk.StringVar()
        self.category, self.budget = tk.StringVar(), tk.StringVar()
        self._row(money, 0, "Period", ttk.Combobox(money, textvariable=self.period,
                                                   values=self.PERIODS, state="readonly", width=14))
        self._row(money, 1, "From / To", self._pair(money, self.money_from, self.money_to))
        self._category_box = ttk.Combobox(money, textvariable=self.category, state="readonly",
                                          width=14)
        self._row(money, 2, "Category", self._category_box)
        self._row(money, 3, "Budget #", ttk.Entry(money, textvariable=self.budget, width=8))
        ttk.Button(money, text="Apply", command=self.apply_money_filter).grid(row=4, column=1, sticky="w")
        self.money_result = ttk.Label(money, text="", justify="left")
        self.money_result.grid(row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))

    @staticmethod
    def _row(parent, row, label, widget) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=2)
        widget.grid(row=row, column=1, sticky="w", pady=2)

    @staticmethod
    def _pair(parent, first, second) -> ttk.Frame:
        frame = ttk.Frame(parent)
        ttk.Entry(frame, textvariable=first, width=11).pack(side="left")
        ttk.Entry(frame, textvariable=second, width=11).pack(side="left", padx=(4, 0))
        return frame

    def refresh(self) -> None:
        text = self._formatter.render(self._controller.get_dashboard(self.user_id))
        self._overview.configure(state="normal")
        self._overview.delete("1.0", "end")
        self._overview.insert("1.0", text)
        self._overview.configure(state="disabled")
        self._category_box.configure(values=["(all)"] + [c.name for c in self._expenses.list_categories()])

    @staticmethod
    def _date(text: str) -> date | None:
        text = text.strip()
        if not text:
            return None
        try:
            return parse("date", text)
        except ValueError:
            raise ValueError("Dates must look like 2026-12-16.") from None

    def apply_goal_filter(self) -> None:
        try:
            goals = self._controller.filter_goals(self.user_id, self.goal_status.get(),
                                                  self._date(self.goal_from.get()),
                                                  self._date(self.goal_to.get()))
        except ValueError as exc:
            self.dialogs.error(str(exc))
            return
        lines = [f"• {g.title} (target {g.target_date})" for g in goals]
        self.goal_result.configure(text="\n".join(lines) or "No goals match these filters.")

    def apply_money_filter(self) -> None:
        try:
            period = self.period.get()
            if period == "This week":
                start, end = self._controller.week_range(date.today())
            elif period == "This month":
                start, end = self._controller.month_range(date.today())
            else:
                start, end = self._date(self.money_from.get()), self._date(self.money_to.get())
                if start is None or end is None:
                    raise ValueError("Enter both dates for a custom range.")
            category_id = next((c.category_id for c in self._expenses.list_categories()
                                if c.name == self.category.get()), None)
            budget_text = self.budget.get().strip()
            if budget_text and not budget_text.isdigit():
                raise ValueError("Budget # must be a number.")
            summary = self._controller.financial_summary(
                self.user_id, start, end, category_id, int(budget_text) if budget_text else None)
        except ValueError as exc:
            self.dialogs.error(str(exc))
            return
        self.money_result.configure(text=self._formatter.format_finances(summary))
