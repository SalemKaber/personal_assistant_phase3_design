from ...controllers.appointment_controller import AppointmentController
from ...models.appointment import Appointment
from .base_tab import BaseTab
from .dialogs import Field


class AppointmentsTab(BaseTab):
    """UC-04 and UC-05: appointments with the conflict warning."""

    title = "Appointments"

    def __init__(self, master, user_id, dialogs, controller: AppointmentController):
        super().__init__(master, user_id, dialogs)
        self._controller = controller
        self._table = self.make_table(self, [("date", "Date", 110), ("start", "Start", 70),
                                             ("end", "End", 70), ("title", "Title", 260),
                                             ("notes", "Notes", 260)])
        self.make_buttons(self, [("Add appointment", self.add), ("Edit", self.edit),
                                 ("Delete", self.delete)])

    @staticmethod
    def _fields():
        return [Field("title", "Title"), Field("day", "Date", "date"),
                Field("start_time", "Start time", "time"), Field("end_time", "End time", "time"),
                Field("notes", "Notes", optional=True)]

    @staticmethod
    def _initial(a: Appointment) -> dict:
        return {"title": a.title, "day": a.date, "start_time": a.start_time,
                "end_time": a.end_time, "notes": a.notes}

    def refresh(self) -> None:
        self.fill(self._table, self._controller.list_appointments(self.user_id),
                  lambda a: (a.date, a.start_time.strftime("%H:%M"),
                             a.end_time.strftime("%H:%M"), a.title, a.notes))

    def add(self) -> None:
        self._save("Add appointment", None,
                   lambda v, anyway: self._controller.create_appointment(
                       self.user_id, save_anyway=anyway, **v))

    def edit(self) -> None:
        current = self.selected(self._table, "an appointment")
        if current:
            self._save("Edit appointment", self._initial(current),
                       lambda v, anyway: self._controller.update_appointment(
                           self.user_id, current.appointment_id, save_anyway=anyway, **v))

    def _save(self, title: str, initial: dict | None, action) -> None:
        """FR-04: on overlap, list the conflicts and let the user save anyway or change it."""
        values = initial
        while True:
            values = self.dialogs.form(title, self._fields(), values)
            if values is None:
                return
            values["notes"] = values["notes"] or ""
            result = self.call(action, values, False)
            if result is None:                           # invalid data: form opens again
                continue
            if not result.saved and result.conflicts:
                listing = "\n".join(f"• {a.date} {a.start_time:%H:%M}-{a.end_time:%H:%M} {a.title}"
                                    for a in result.conflicts)
                if self.dialogs.confirm(f"This appointment overlaps with:\n{listing}\n\n"
                                        "Yes = Save anyway      No = Change appointment"):
                    action(values, True)
                else:
                    continue                             # Change appointment: edit again
            self.refresh()
            return

    def delete(self) -> None:
        current = self.selected(self._table, "an appointment")
        if current and self.dialogs.confirm(f"Delete the appointment '{current.title}'?"):
            self._controller.delete_appointment(self.user_id, current.appointment_id)
            self.refresh()
