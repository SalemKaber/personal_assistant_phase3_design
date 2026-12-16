from ..controllers.budget_controller import BudgetController
from ..controllers.expense_controller import ExpenseController
from ..models.alert_type import AlertType
from ..models.budget import Budget
from ..models.budget_status import BudgetStatus
from ..models.category import Category
from ..models.expense import Expense
from .base_view import ScreenView


class BudgetView(ScreenView):
    """Budgets, their status, and expenses (UC-09, UC-10, UC-11)."""

    menu_title = "Budgets and expenses"
    ALERT_LABELS = {AlertType.NONE: "", AlertType.THRESHOLD_REACHED: " !! threshold reached",
                    AlertType.BUDGET_EXCEEDED: " !! budget exceeded"}

    def __init__(self, budget_controller: BudgetController, expense_controller: ExpenseController):
        self._budget_controller = budget_controller
        self._expense_controller = expense_controller

    # ---- Formatting ----
    def format_status(self, status: BudgetStatus) -> str:
        return (f"Budget #{status.budget_id}: spent {status.total_spent:.2f}, "
                f"remaining {status.remaining:.2f}{self.ALERT_LABELS[status.alert]}")

    def format_budget(self, budget: Budget) -> str:
        limits = []
        if budget.period_start:
            limits.append(f"{budget.period_start} to {budget.period_end}")
        if budget.category_id is not None:
            limits.append(f"category {self._category_name(budget.category_id)}")
        return (f"#{budget.budget_id} {budget.amount:.2f} ({', '.join(limits)}), "
                f"alert at {budget.threshold_percent}%")

    def format_expense(self, expense: Expense) -> str:
        text = (f"{expense.date} {expense.amount:.2f} "
                f"({self._category_name(expense.category_id)})")
        return f"{text} - {expense.description}" if expense.description else text

    def render(self, data: list[BudgetStatus]) -> str:
        return self.section("Budgets", (self.format_status(s) for s in data), "No budgets yet.")

    def render_expenses(self, expenses: list[Expense]) -> str:
        return self.section("Expenses", (self.format_expense(e) for e in expenses),
                            "No expenses recorded.")

    def render_alerts(self, statuses: list[BudgetStatus]) -> str:
        """New in-app alerts created by this change (FR-10)."""
        return "\n".join(f"ALERT: {s.notification.display_text()}"
                         for s in statuses if s.notification is not None)

    # ---- Screen ----
    def run(self, user_id: str) -> None:
        self._user_id = user_id
        self.run_menu(self.menu_title, [
            ("View budgets", self._list_budgets), ("Add budget", self._add_budget),
            ("Edit budget", self._edit_budget), ("Delete budget", self._delete_budget),
            ("View expenses", self._list_expenses), ("Add expense", self._add_expense),
            ("Edit expense", self._edit_expense), ("Delete expense", self._delete_expense),
            ("Add category", self._add_category)])

    def _categories(self) -> list[Category]:
        return self._expense_controller.list_categories()

    def _category_name(self, category_id: int) -> str:
        return next((c.name for c in self._categories() if c.category_id == category_id),
                    str(category_id))

    def _pick_category(self, title: str = "Category") -> int:
        categories = self._categories()
        return categories[self.choose(title, [c.name for c in categories])].category_id

    def _budgets(self) -> list[Budget]:
        return self._budget_controller.get_user_budgets(self._user_id)

    def _expenses(self) -> list[Expense]:
        return self._expense_controller.list_expenses(self._user_id)

    def _list_budgets(self) -> None:
        budgets = self._budgets()
        if not budgets:
            self.show("No budgets yet.")
        for budget in budgets:
            status = self._budget_controller.get_status(self._user_id, budget.budget_id)
            self.show(f"  - {self.format_budget(budget)}\n    {self.format_status(status)}")

    def _budget_details(self, current: Budget | None = None):
        amount = self.ask_number("Amount", current.amount if current else None)
        threshold = self.ask_number("Alert threshold % (1-100)",
                                    current.threshold_percent if current else 80, whole=True)
        limit = self.choose("Limit the budget by", ["Period", "Category", "Period and category"])
        start = end = category_id = None
        if limit in (0, 2):
            start = self.ask_date("Start date", current.period_start if current else None)
            end = self.ask_date("End date", current.period_end if current else None)
        if limit in (1, 2):
            category_id = self._pick_category()
        return amount, threshold, start, end, category_id

    def _add_budget(self) -> None:
        status = self._budget_controller.create_budget(self._user_id, *self._budget_details())
        self.show(f"Budget saved. {self.format_status(status)}")
        self._show_alert(status)

    def _edit_budget(self) -> None:
        budget = self.pick("Which budget?", self._budgets(), self.format_budget)
        if budget is not None:
            status = self._budget_controller.edit_budget(self._user_id, budget.budget_id,
                                                         *self._budget_details(budget))
            self.show(f"Budget updated. {self.format_status(status)}")
            self._show_alert(status)

    def _delete_budget(self) -> None:
        budget = self.pick("Which budget?", self._budgets(), self.format_budget)
        if budget and self.confirm("Delete this budget? Its expenses are kept."):
            self._budget_controller.delete_budget(self._user_id, budget.budget_id)
            self.show("Budget deleted.")

    def _list_expenses(self) -> None:
        self.show(self.render_expenses(self._expenses()))

    def _expense_details(self, current: Expense | None = None):
        return (self.ask_number("Amount", current.amount if current else None),
                self.ask_date("Date", current.date if current else None),
                self._pick_category(),
                self.ask("Description (optional)", current.description if current else None,
                         optional=True))

    def _show_result(self, result) -> None:
        for status in result.budgets:
            self.show(f"  {self.format_status(status)}")
        alerts = self.render_alerts(result.budgets)
        if alerts:
            self.show(alerts)

    def _show_alert(self, status: BudgetStatus) -> None:
        alerts = self.render_alerts([status])
        if alerts:
            self.show(alerts)

    def _add_expense(self) -> None:
        result = self._expense_controller.add_expense(self._user_id, *self._expense_details())
        self.show(f"Expense saved: {self.format_expense(result.expense)}")
        self._show_result(result)

    def _edit_expense(self) -> None:
        expense = self.pick("Which expense?", self._expenses(), self.format_expense)
        if expense is not None:
            result = self._expense_controller.edit_expense(self._user_id, expense.expense_id,
                                                           *self._expense_details(expense))
            self.show("Expense updated.")
            self._show_result(result)

    def _delete_expense(self) -> None:
        expense = self.pick("Which expense?", self._expenses(), self.format_expense)
        if expense and self.confirm("Delete this expense?"):
            self._expense_controller.delete_expense(self._user_id, expense.expense_id)
            self.show("Expense deleted.")

    def _add_category(self) -> None:
        category = self._expense_controller.add_category(self.ask("Category name"))
        self.show(f"Category ready: {category.name}")
