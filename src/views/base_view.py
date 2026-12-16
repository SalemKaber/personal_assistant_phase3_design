from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Sequence
from datetime import date, datetime, time
from typing import Any, TypeVar

R = TypeVar("R")
T = TypeVar("T")


class Cancelled(Exception):
    """The user left a required field empty: the current operation is cancelled (A5)."""


class BaseView(ABC):
    """Console view contract (View layer of MVC): shows data, reads input, reports errors.

    No business logic here. Each screen overrides render() for its own data
    (polymorphism); the shared formatting, input and error handling live in this class.
    """

    @abstractmethod
    def render(self, data: Any) -> str:
        """Text for the screen's main data."""

    # ---- Output ----
    @staticmethod
    def show(text: str) -> None:
        print(text)

    @staticmethod
    def section(title: str, lines: Iterable[str], empty_message: str) -> str:
        """A titled list, or an empty-state message (UC-12 A1-A4)."""
        lines = list(lines)
        body = "\n".join(f"  - {line}" for line in lines) if lines else f"  {empty_message}"
        return f"{title}\n{body}"

    @staticmethod
    def error(message: str) -> str:
        return f"Error: {message}"

    def attempt(self, action: Callable[..., R], *args: Any,
                **kwargs: Any) -> tuple[R | None, str | None]:
        """Calls a controller method. Invalid input (ValueError from a model or service)
        becomes a message for the user instead of a crash (NFR-05)."""
        try:
            return action(*args, **kwargs), None
        except ValueError as exc:
            return None, self.error(str(exc))

    # ---- Input (empty answer = cancel, or keep the current value when one is shown) ----
    @staticmethod
    def ask(prompt: str, default: str | None = None, optional: bool = False) -> str | None:
        shown = f" [{default}]" if default not in (None, "") else ""
        answer = input(f"{prompt}{shown}: ").strip()
        if answer:
            return answer
        if default is not None:
            return default
        if optional:
            return None
        raise Cancelled

    def ask_date(self, prompt: str, default: date | None = None,
                 optional: bool = False) -> date | None:
        while True:
            answer = self.ask(f"{prompt} (YYYY-MM-DD)", _text(default), optional)
            if answer is None:
                return None
            try:
                return date.fromisoformat(answer)
            except ValueError:
                self.show(self.error("Please enter a date like 2026-12-16."))

    def ask_time(self, prompt: str, default: time | None = None) -> time:
        while True:
            answer = self.ask(f"{prompt} (HH:MM)", default.strftime("%H:%M") if default else None)
            try:
                return time.fromisoformat(answer)
            except ValueError:
                self.show(self.error("Please enter a time like 09:30."))

    def ask_number(self, prompt: str, default: float | None = None, whole: bool = False,
                   optional: bool = False) -> float | int | None:
        while True:
            answer = self.ask(prompt, _text(default), optional)
            if answer is None:
                return None
            try:
                return int(answer) if whole else float(answer)
            except ValueError:
                self.show(self.error("Please enter a number."))

    def choose(self, title: str, options: Sequence[str]) -> int:
        """Numbered options; returns the chosen index (0-based)."""
        self.show(title)
        for number, option in enumerate(options, 1):
            self.show(f"  {number}. {option}")
        while True:
            answer = self.ask("Choose a number")
            if answer.isdigit() and 1 <= int(answer) <= len(options):
                return int(answer) - 1
            self.show(self.error(f"Please enter a number from 1 to {len(options)}."))

    def pick(self, title: str, items: Sequence[T], describe: Callable[[T], str]) -> T | None:
        if not items:
            self.show(f"{title}: nothing to choose.")
            return None
        return items[self.choose(title, [describe(item) for item in items])]

    def confirm(self, question: str) -> bool:
        return (self.ask(f"{question} (y/n)", optional=True) or "").lower() in ("y", "yes")

    def run_menu(self, title: str, actions: Sequence[tuple[str, Callable[[], None]]]) -> None:
        """Shows a menu until the user picks Back. Each action runs safely: a cancelled
        input or invalid data shows a message and returns to the menu."""
        while True:
            index = self._menu_choice(title, [label for label, _ in actions] + ["Back"])
            if index == len(actions):
                return
            try:
                actions[index][1]()
            except Cancelled:
                self.show("Cancelled. Nothing was saved.")
            except ValueError as exc:
                self.show(self.error(str(exc)))

    def _menu_choice(self, title: str, options: Sequence[str]) -> int:
        self.show(f"\n=== {title} ===")
        while True:
            try:
                return self.choose("", options)
            except Cancelled:
                self.show(self.error("Please choose an option."))


class ScreenView(BaseView):
    """A screen in the main menu. The console app opens any screen through run()."""

    menu_title: str = ""

    @abstractmethod
    def run(self, user_id: str) -> None:
        """Shows this screen's menu for the logged-in user."""


def _text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)
