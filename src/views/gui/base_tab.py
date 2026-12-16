from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from tkinter import ttk
from typing import Any, TypeVar

from .dialogs import Dialogs

R = TypeVar("R")


class BaseTab(ttk.Frame, ABC):
    """One tab of the main window (View layer). No business logic: it reads input,
    calls a controller and shows the result.

    Shared by all tabs (inheritance): the record table, the button bar, and safe calls
    that turn a ValueError into an error message (NFR-05). Each tab implements
    refresh() for its own data (polymorphism): the window refreshes any tab the same way.
    """

    title = ""

    def __init__(self, master, user_id: str, dialogs: Dialogs):
        super().__init__(master, padding=10)
        self.user_id = user_id
        self.dialogs = dialogs
        self._rows: dict[str, Any] = {}

    @abstractmethod
    def refresh(self) -> None:
        """Reload this tab's data from the controllers."""

    # ---- Building blocks ----
    def make_table(self, parent, columns: Sequence[tuple[str, str, int]],
                   height: int = 14) -> ttk.Treeview:
        """columns: (key, heading, width)."""
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        table = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                             height=height, selectmode="browse")
        for key, heading, width in columns:
            table.heading(key, text=heading)
            table.column(key, width=width, anchor="w")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return table

    def make_buttons(self, parent, buttons: Sequence[tuple[str, Callable[[], None]]]) -> ttk.Frame:
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(8, 0))
        for text, command in buttons:
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, 6))
        return bar

    def fill(self, table: ttk.Treeview, items: Sequence[Any],
             row: Callable[[Any], Sequence[Any]], tag: Callable[[Any], str] | None = None) -> None:
        """Shows items in the table and remembers which object each row is."""
        table.delete(*table.get_children())
        for index, item in enumerate(items):
            iid = f"{id(table)}-{index}"
            self._rows[iid] = item
            table.insert("", "end", iid=iid, values=list(row(item)),
                         tags=(tag(item),) if tag else ())

    def selected(self, table: ttk.Treeview, what: str = "an item") -> Any | None:
        selection = table.selection()
        if not selection:
            self.dialogs.error(f"Please select {what} first.")
            return None
        return self._rows.get(selection[0])

    def call(self, action: Callable[..., R], *args: Any, **kwargs: Any) -> R | None:
        """Calls a controller; invalid data shows its message instead of crashing."""
        try:
            return action(*args, **kwargs)
        except ValueError as exc:
            self.dialogs.error(str(exc))
            return None

    def form_until_valid(self, title: str, fields, initial: dict | None,
                         submit: Callable[[dict], R]) -> R | None:
        """Opens the form; if the service rejects the data, shows why and opens the form
        again with what the user typed. Cancel returns None and saves nothing."""
        values = initial
        while True:
            values = self.dialogs.form(title, fields, values)
            if values is None:
                return None
            try:
                return submit(values)
            except ValueError as exc:
                self.dialogs.error(str(exc))
