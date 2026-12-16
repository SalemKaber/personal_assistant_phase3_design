from dataclasses import dataclass


@dataclass(frozen=True)
class FinancialSummary:
    """Read-only result shown on the dashboard (FR-11, UC-12, UC-13).

    remaining_budget is None when no budget matches the filter (UC-11 A3):
    the summary then shows the expense total only.
    """
    period: str
    category: str | None
    total_expenses: float
    remaining_budget: float | None

    def get_total(self) -> float:
        return self.total_expenses

    def get_remaining(self) -> float | None:
        return self.remaining_budget
