from datetime import date

from ..models.category import Category
from ..models.expense import Expense
from ..services.expense_service import ExpenseResult, ExpenseService


class ExpenseController:
    """Receives the expense screen's requests and passes them to ExpenseService."""

    def __init__(self, service: ExpenseService):
        self._service = service

    def list_expenses(self, user_id: str) -> list[Expense]:
        return self._service.list_expenses(user_id)

    def add_expense(self, user_id: str, amount: float, day: date, category_id: int,
                    description: str | None = None) -> ExpenseResult:
        return self._service.add_expense(user_id, amount, day, category_id, description)

    def edit_expense(self, user_id: str, expense_id: int, amount: float, day: date,
                     category_id: int, description: str | None = None) -> ExpenseResult | None:
        return self._service.edit_expense(user_id, expense_id, amount, day, category_id,
                                          description)

    def delete_expense(self, user_id: str, expense_id: int) -> bool:
        return self._service.delete_expense(user_id, expense_id)

    def list_categories(self) -> list[Category]:
        return self._service.list_categories()

    def add_category(self, name: str) -> Category:
        return self._service.add_category(name)
