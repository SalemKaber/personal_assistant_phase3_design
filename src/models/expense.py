import datetime as dt

from .owned_entity import OwnedEntity


class Expense(OwnedEntity):
    """A recorded expense: amount, date, category and optional description (FR-09).

    One currency only (A-04), so the amount is a plain number.
    """

    def __init__(self, expense_id: int, user_id: str, amount: float, date: dt.date,
                 category_id: int, description: str | None = None):
        super().__init__(user_id)
        self._expense_id = expense_id
        self.edit(amount, date, category_id, description)

    @property
    def expense_id(self) -> int:
        return self._expense_id

    @property
    def entity_id(self) -> int:
        return self._expense_id

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def date(self) -> dt.date:
        return self._date

    @property
    def category_id(self) -> int:
        return self._category_id

    @property
    def description(self) -> str | None:
        return self._description

    def edit(self, amount: float, date: dt.date, category_id: int,
             description: str | None = None) -> None:
        """Checks all fields, then applies them (UC-10 E1)."""
        if amount is None or amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        if not isinstance(date, dt.date):
            raise ValueError("Date is required.")
        if category_id is None:
            raise ValueError("Category is required.")
        self._amount = float(amount)
        self._date = date
        self._category_id = category_id
        self._description = description.strip() if description and description.strip() else None

    def validate(self) -> bool:
        """Kept from Phase 2 (validate()); an Expense built without error is valid."""
        return self._amount > 0

    def __repr__(self) -> str:
        return (f"Expense(id={self._expense_id!r}, amount={self._amount}, "
                f"date={self._date}, category={self._category_id})")
