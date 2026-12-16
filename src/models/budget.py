import datetime as dt

from .owned_entity import OwnedEntity


class Budget(OwnedEntity):
    """FR-08: an amount and an alert threshold, limited by a period and/or a category.

    One expense can count toward several budgets, e.g. a period budget and a category
    budget at the same time (refined design: Budget-Expense is many-to-many).
    A Budget object is always valid; bad input raises ValueError with the reason (NFR-05).
    """

    def __init__(self, budget_id: int, user_id: str, amount: float, threshold_percent: int,
                 period_start: dt.date | None = None, period_end: dt.date | None = None,
                 category_id: int | None = None):
        super().__init__(user_id)
        self._budget_id = budget_id
        self.edit(amount, threshold_percent, period_start, period_end, category_id)

    @property
    def budget_id(self) -> int:
        return self._budget_id

    @property
    def entity_id(self) -> int:
        return self._budget_id

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def threshold_percent(self) -> int:
        return self._threshold_percent

    @property
    def period_start(self) -> dt.date | None:
        return self._period_start

    @property
    def period_end(self) -> dt.date | None:
        return self._period_end

    @property
    def category_id(self) -> int | None:
        return self._category_id

    def edit(self, amount: float, threshold_percent: int,
             period_start: dt.date | None = None, period_end: dt.date | None = None,
             category_id: int | None = None) -> None:
        """Checks all values together, then applies them (UC-09 E1, E2)."""
        self._check(amount, threshold_percent, period_start, period_end, category_id)
        self._amount = float(amount)
        self._threshold_percent = int(threshold_percent)
        self._period_start, self._period_end = period_start, period_end
        self._category_id = category_id

    @staticmethod
    def _check(amount, threshold_percent, start, end, category_id) -> None:
        if amount is None or amount <= 0:
            raise ValueError("Budget amount must be greater than zero.")
        if threshold_percent is None or not 1 <= threshold_percent <= 100:
            raise ValueError("Alert threshold must be between 1 and 100 percent.")
        if (start is None) != (end is None):
            raise ValueError("A period needs both a start date and an end date.")
        if start is not None and end < start:
            raise ValueError("The end date cannot be before the start date.")
        if start is None and category_id is None:
            raise ValueError("Enter a period, a category, or both.")

    def is_valid(self) -> bool:
        """Kept for callers that check before saving; a Budget built without error is valid."""
        try:
            self._check(self._amount, self._threshold_percent, self._period_start,
                        self._period_end, self._category_id)
        except ValueError:
            return False
        return True

    @property
    def threshold_amount(self) -> float:
        """Spending at which the 'threshold reached' alert starts."""
        return self._amount * self._threshold_percent / 100

    def covers(self, expense) -> bool:
        """True when this budget counts the expense (same user, category and period)."""
        if not self.is_owned_by(expense.user_id):
            return False
        if self._category_id not in (None, expense.category_id):
            return False
        return self._period_start is None or self._period_start <= expense.date <= self._period_end

    def __repr__(self) -> str:
        return (f"Budget(id={self._budget_id!r}, amount={self._amount}, "
                f"threshold={self._threshold_percent}%, period={self._period_start}..{self._period_end}, "
                f"category={self._category_id})")
