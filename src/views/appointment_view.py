from ..controllers.appointment_controller import AppointmentController
from ..models.appointment import Appointment
from ..services.appointment_service import AppointmentResult
from .base_view import ScreenView


class AppointmentView(ScreenView):
    """Appointments and the conflict warning (UC-04, UC-05)."""

    menu_title = "Appointments"

    def __init__(self, appointment_controller: AppointmentController):
        self._appointment_controller = appointment_controller

    def format_appointment(self, appointment: Appointment) -> str:
        text = (f"{appointment.date} {appointment.start_time:%H:%M}-"
                f"{appointment.end_time:%H:%M} {appointment.title}")
        return f"{text} ({appointment.notes})" if appointment.notes else text

    def render(self, data: list[Appointment]) -> str:
        return self.section("Appointments", (self.format_appointment(a) for a in data),
                            "No appointments yet.")

    def render_result(self, result: AppointmentResult) -> str:
        """FR-04: list the overlapping appointments and offer the two choices."""
        if result.saved:
            return "Appointment saved."
        if not result.conflicts:
            return self.error("Appointment not found.")
        warning = self.section("Warning: this appointment overlaps with:",
                               (self.format_appointment(a) for a in result.conflicts), "")
        return f"{warning}\nChoose: [1] Save anyway  [2] Change appointment"

    def run(self, user_id: str) -> None:
        self._user_id = user_id
        self.run_menu(self.menu_title, [
            ("View appointments", self._list), ("Add appointment", self._add),
            ("Edit appointment", self._edit), ("Delete appointment", self._delete)])

    def _appointments(self) -> list[Appointment]:
        return self._appointment_controller.list_appointments(self._user_id)

    def _list(self) -> None:
        self.show(self.render(self._appointments()))

    def _details(self, current: Appointment | None = None):
        return (self.ask("Title", current.title if current else None),
                self.ask_date("Date", current.date if current else None),
                self.ask_time("Start time", current.start_time if current else None),
                self.ask_time("End time", current.end_time if current else None),
                self.ask("Notes (optional)", current.notes if current else None,
                         optional=True) or "")

    def _save(self, action, *args) -> None:
        """Runs create or update; on a conflict asks "Save anyway" or "Change" (UC-05)."""
        result = action(self._user_id, *args)
        self.show(self.render_result(result))
        if not result.saved and result.conflicts:
            if self.choose("", ["Save anyway", "Change appointment"]) == 0:
                self.show(self.render_result(action(self._user_id, *args, save_anyway=True)))
            else:
                self.show("Not saved. Choose another time and try again.")

    def _add(self) -> None:
        self._save(self._appointment_controller.create_appointment, *self._details())

    def _edit(self) -> None:
        current = self.pick("Which appointment?", self._appointments(), self.format_appointment)
        if current is not None:
            self._save(self._appointment_controller.update_appointment,
                       current.appointment_id, *self._details(current))

    def _delete(self) -> None:
        current = self.pick("Which appointment?", self._appointments(), self.format_appointment)
        if current and self.confirm(f"Delete '{current.title}'?"):
            self._appointment_controller.delete_appointment(self._user_id,
                                                            current.appointment_id)
            self.show("Appointment deleted.")
