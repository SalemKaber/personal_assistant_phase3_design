from dataclasses import dataclass, field
from datetime import date, time
from uuid import uuid4

from ..models.appointment import Appointment
from ..repositories.interfaces import AppointmentRepository
from .ownership import get_owned


@dataclass
class AppointmentResult:
    """saved=False with conflicts: show the warning ("Save anyway" / "Change appointment")."""
    saved: bool
    conflicts: list[Appointment] = field(default_factory=list)
    appointment: Appointment | None = None


class AppointmentService:
    """UC-04, UC-05: appointments with conflict detection (FR-03, FR-04)."""

    def __init__(self, appointments: AppointmentRepository):
        self._appointments = appointments

    def list_appointments(self, user_id: str) -> list[Appointment]:
        """UC-04 step 1: sorted by date and start time."""
        return sorted(self._appointments.list_by_user(user_id),
                      key=lambda a: (a.date, a.start_time))

    def create_appointment(self, user_id: str, title: str, day: date, start_time: time,
                           end_time: time, notes: str = "",
                           save_anyway: bool = False) -> AppointmentResult:
        """UC-04 steps 2-5 with UC-05. Building the Appointment validates it (3a)."""
        candidate = Appointment(uuid4().hex, user_id, title, day, start_time, end_time, notes)
        return self._save_checked(user_id, candidate, None, save_anyway)

    def update_appointment(self, user_id: str, appointment_id: str, title: str, day: date,
                           start_time: time, end_time: time, notes: str = "",
                           save_anyway: bool = False) -> AppointmentResult:
        """UC-04 step 6. The new version is a separate object, so "Change appointment"
        (not saved) leaves the stored details unchanged. Not compared with itself."""
        if get_owned(self._appointments, user_id, appointment_id) is None:
            return AppointmentResult(False)
        candidate = Appointment(appointment_id, user_id, title, day, start_time, end_time, notes)
        return self._save_checked(user_id, candidate, appointment_id, save_anyway)

    def delete_appointment(self, user_id: str, appointment_id: str) -> bool:
        """UC-04 step 7."""
        if get_owned(self._appointments, user_id, appointment_id) is None:
            return False
        self._appointments.delete(appointment_id)
        return True

    def _save_checked(self, user_id: str, candidate: Appointment, exclude_id: str | None,
                      save_anyway: bool) -> AppointmentResult:
        conflicts = self._appointments.find_overlaps(user_id, candidate, exclude_id)
        if conflicts and not save_anyway:
            return AppointmentResult(False, conflicts)        # UC-05 3a.2: nothing saved
        self._appointments.save(candidate)                    # no conflict, or 3a.1
        return AppointmentResult(True, conflicts, candidate)
