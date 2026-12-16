class Category:
    """A spending category shared by expenses and budgets (Phase 2: Category)."""

    def __init__(self, category_id: int, name: str):
        self._category_id = category_id
        self.rename(name)

    @property
    def category_id(self) -> int:
        return self._category_id

    @property
    def name(self) -> str:
        return self._name

    def rename(self, name: str) -> None:
        if not name or not name.strip():
            raise ValueError("Category name cannot be empty.")
        self._name = name.strip()

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Category) and other.category_id == self._category_id

    def __hash__(self) -> int:
        return hash(self._category_id)

    def __repr__(self) -> str:
        return f"Category(id={self._category_id!r}, name={self._name!r})"
