"""Converts models to plain dicts for JSON files and back (data access concern, so it lives
in the repository layer and the models stay free of storage details)."""
from datetime import date, datetime, time
from typing import Any

from ..models.alert_type import AlertType
from ..models.appointment import Appointment
from ..models.budget import Budget
from ..models.budget_alert import BudgetAlert
from ..models.category import Category
from ..models.event import Event
from ..models.event_reminder import EventReminder
from ..models.expense import Expense
from ..models.notification import Notification
from ..models.personal_goal import PersonalGoal
from ..models.progress_update import ProgressUpdate
from ..models.task import Task
from ..models.user import User

Data = dict[str, Any]


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _iso(value) -> str | None:
    return value.isoformat() if value is not None else None


def user_to_dict(u: User) -> Data:
    return {"user_id": u.user_id, "email": u.email, "password_hash": u.password_hash,
            "notifications_enabled": u.notifications_enabled, "currency": u.currency}


def user_from_dict(d: Data) -> User:
    return User(d["user_id"], d["email"], d["password_hash"], d["notifications_enabled"],
                d["currency"])


def appointment_to_dict(a: Appointment) -> Data:
    return {"appointment_id": a.appointment_id, "user_id": a.user_id, "title": a.title,
            "date": _iso(a.date), "start_time": _iso(a.start_time),
            "end_time": _iso(a.end_time), "notes": a.notes}


def appointment_from_dict(d: Data) -> Appointment:
    return Appointment(d["appointment_id"], d["user_id"], d["title"], _d(d["date"]),
                       time.fromisoformat(d["start_time"]), time.fromisoformat(d["end_time"]),
                       d["notes"])


def task_to_dict(t: Task) -> Data:
    return {"task_id": t.task_id, "user_id": t.user_id, "title": t.title,
            "due_date": _iso(t.due_date), "priority": t.priority, "status": t.status}


def task_from_dict(d: Data) -> Task:
    return Task(d["task_id"], d["user_id"], d["title"], _d(d["due_date"]), d["priority"],
                d["status"])


def goal_to_dict(g: PersonalGoal) -> Data:
    return {"goal_id": g.goal_id, "user_id": g.user_id, "title": g.title,
            "target_date": _iso(g.target_date), "status": g.status}


def goal_from_dict(d: Data) -> PersonalGoal:
    return PersonalGoal(d["goal_id"], d["user_id"], d["title"], _d(d["target_date"]),
                        d["status"])


def progress_to_dict(p: ProgressUpdate) -> Data:
    return {"update_id": p.update_id, "goal_id": p.goal_id, "description": p.description,
            "update_date": _iso(p.update_date)}


def progress_from_dict(d: Data) -> ProgressUpdate:
    return ProgressUpdate(d["update_id"], d["goal_id"], d["description"], _d(d["update_date"]))


def event_to_dict(e: Event) -> Data:
    return {"event_id": e.event_id, "user_id": e.user_id, "title": e.title,
            "event_date": _iso(e.event_date), "event_time": _iso(e.event_time),
            "description": e.description}


def event_from_dict(d: Data) -> Event:
    return Event(d["event_id"], d["user_id"], d["title"], _d(d["event_date"]),
                 time.fromisoformat(d["event_time"]), d["description"])


def notification_to_dict(n: Notification) -> Data:
    """Stores the subclass name so the right class is rebuilt (polymorphic storage)."""
    data = {"type": type(n).__name__, "notification_id": n.notification_id,
            "user_id": n.user_id, "message": n.message, "is_enabled": n.is_enabled,
            "notification_date": _iso(n.notification_date), "created_at": _iso(n.created_at),
            "is_read": n.is_read}
    if isinstance(n, EventReminder):
        data["event_id"] = n.event_id
    elif isinstance(n, BudgetAlert):
        data.update(budget_id=n.budget_id, alert_type=n.alert_type.value,
                    budget_amount=n.budget_amount, threshold_percent=n.threshold_percent)
    return data


def notification_from_dict(d: Data) -> Notification:
    common = (d["notification_id"], d["user_id"], d["message"], d["is_enabled"],
              datetime.fromisoformat(d["notification_date"]),
              datetime.fromisoformat(d["created_at"]), d["is_read"])
    if d["type"] == "EventReminder":
        return EventReminder(*common, event_id=d["event_id"])
    if d["type"] == "BudgetAlert":
        return BudgetAlert(*common, budget_id=d["budget_id"],
                           alert_type=AlertType(d["alert_type"]),
                           budget_amount=d["budget_amount"],
                           threshold_percent=d["threshold_percent"])
    raise ValueError(f"Unknown notification type: {d['type']}")


def budget_to_dict(b: Budget) -> Data:
    return {"budget_id": b.budget_id, "user_id": b.user_id, "amount": b.amount,
            "threshold_percent": b.threshold_percent, "period_start": _iso(b.period_start),
            "period_end": _iso(b.period_end), "category_id": b.category_id}


def budget_from_dict(d: Data) -> Budget:
    return Budget(d["budget_id"], d["user_id"], d["amount"], d["threshold_percent"],
                  _d(d["period_start"]), _d(d["period_end"]), d["category_id"])


def expense_to_dict(e: Expense) -> Data:
    return {"expense_id": e.expense_id, "user_id": e.user_id, "amount": e.amount,
            "date": _iso(e.date), "category_id": e.category_id, "description": e.description}


def expense_from_dict(d: Data) -> Expense:
    return Expense(d["expense_id"], d["user_id"], d["amount"], _d(d["date"]),
                   d["category_id"], d["description"])


def category_to_dict(c: Category) -> Data:
    return {"category_id": c.category_id, "name": c.name}


def category_from_dict(d: Data) -> Category:
    return Category(d["category_id"], d["name"])
