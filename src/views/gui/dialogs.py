"""Pop-up windows used by every tab: forms, messages and confirmations."""
import tkinter as tk
from dataclasses import dataclass
from datetime import date, time
from tkinter import messagebox, ttk
from typing import Any, Sequence


@dataclass(frozen=True)
class Field:
    """One input in a form. kind: text, password, date, time, number, int, choice, check."""
    name: str
    label: str
    kind: str = "text"
    options: Sequence[str] = ()
    optional: bool = False


class Dialogs:
    """Shows dialogs. The tabs use only these methods, so tests can replace this class
    with one that returns prepared answers (no real windows)."""

    def __init__(self, root: tk.Misc):
        self._root = root

    def form(self, title: str, fields: Sequence[Field],
             initial: dict[str, Any] | None = None) -> dict[str, Any] | None:
        return FormDialog(self._root, title, fields, initial or {}).result

    def error(self, message: str) -> None:
        messagebox.showerror("Error", message, parent=self._root)

    def info(self, message: str) -> None:
        messagebox.showinfo("Personal Assistant", message, parent=self._root)

    def warning(self, message: str) -> None:
        messagebox.showwarning("Alert", message, parent=self._root)

    def confirm(self, message: str) -> bool:
        return messagebox.askyesno("Please confirm", message, parent=self._root)

    def text(self, title: str, content: str) -> None:
        window = tk.Toplevel(self._root)
        window.title(title)
        box = tk.Text(window, width=70, height=18, wrap="word", padx=10, pady=10)
        box.insert("1.0", content)
        box.configure(state="disabled")
        box.pack(fill="both", expand=True)
        ttk.Button(window, text="Close", command=window.destroy).pack(pady=6)


class FormDialog(tk.Toplevel):
    """A modal form. Checks the format of dates, times and numbers before closing;
    business rules are checked by the services after it closes."""

    def __init__(self, master: tk.Misc, title: str, fields: Sequence[Field],
                 initial: dict[str, Any]):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.result: dict[str, Any] | None = None
        self._fields = fields
        self._vars: dict[str, tk.Variable] = {}
        body = ttk.Frame(self, padding=14)
        body.pack(fill="both", expand=True)
        for row, field in enumerate(fields):
            label = field.label + ("" if field.optional or field.kind == "check" else " *")
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="w", pady=4, padx=(0, 10))
            self._vars[field.name] = self._widget(body, field, initial.get(field.name), row)
        self._message = ttk.Label(body, text="", foreground="#b00020")
        self._message.grid(row=len(fields), column=0, columnspan=2, sticky="w", pady=(6, 0))
        buttons = ttk.Frame(body)
        buttons.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="Save", command=self._submit).pack(side="right", padx=6)
        self.bind("<Return>", lambda _: self._submit())
        self.bind("<Escape>", lambda _: self.destroy())
        self.transient(master)
        self.grab_set()
        self.wait_window()

    def _widget(self, body: ttk.Frame, field: Field, value: Any, row: int) -> tk.Variable:
        if field.kind == "check":
            var = tk.BooleanVar(value=bool(value))
            ttk.Checkbutton(body, variable=var).grid(row=row, column=1, sticky="w")
            return var
        var = tk.StringVar(value=self._as_text(value))
        if field.kind == "choice":
            widget = ttk.Combobox(body, textvariable=var, values=list(field.options),
                                  state="readonly", width=32)
            if not var.get() and field.options and not field.optional:
                var.set(field.options[0])
        else:
            widget = ttk.Entry(body, textvariable=var, width=34,
                               show="*" if field.kind == "password" else "")
        widget.grid(row=row, column=1, sticky="w")
        if row == 0:
            widget.focus_set()
        hint = {"date": "YYYY-MM-DD", "time": "HH:MM"}.get(field.kind)
        if hint:
            ttk.Label(body, text=hint, foreground="#666").grid(row=row, column=2, sticky="w", padx=6)
        return var

    @staticmethod
    def _as_text(value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, time):
            return value.strftime("%H:%M")
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    def _submit(self) -> None:
        values: dict[str, Any] = {}
        for field in self._fields:
            raw = self._vars[field.name].get()
            if field.kind == "check":
                values[field.name] = raw
                continue
            raw = raw.strip()
            if not raw:
                if not field.optional:
                    self._message.configure(text=f"{field.label} is required.")
                    return
                values[field.name] = None
                continue
            try:
                values[field.name] = parse(field.kind, raw)
            except ValueError:
                example = {"date": "2026-12-16", "time": "09:30"}.get(field.kind, "a number")
                self._message.configure(text=f"{field.label}: please enter {example}.")
                return
        self.result = values
        self.destroy()


def parse(kind: str, raw: str) -> Any:
    if kind == "date":
        return date.fromisoformat(raw)
    if kind == "time":
        return time.fromisoformat(raw)
    if kind == "number":
        return float(raw)
    if kind == "int":
        return int(raw)
    return raw
