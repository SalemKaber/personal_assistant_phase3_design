from datetime import date, time

from ..models.appointment import Appointment
from ..services.appointment_service import AppointmentResult, AppointmentService


class AppointmentController:
    """Receives the appointment screen's requests and passes them to AppointmentService."""

    def __init__(self, service: AppointmentService):
        self._service = service

    def list_appointments(self, user_id: str) -> list[Appointment]:
        return self._service.list_appointments(user_id)

    def create_appointment(self, user_id: str, title: str, day: date, start_time: time,
                           end_time: time, notes: str = "",
                           save_anyway: bool = False) -> AppointmentResult:
        return self._service.create_appointment(user_id, title, day, start_time, end_time,
                                                notes, save_anyway)

    def update_appointment(self, user_id: str, appointment_id: str, title: str, day: date,
                           start_time: time, end_time: time, notes: str = "",
                           save_anyway: bool = False) -> AppointmentResult:
        return self._service.update_appointment(user_id, appointment_id, title, day,
                                                start_time, end_time, notes, save_anyway)

    def delete_appointment(self, user_id: str, appointment_id: str) -> bool:
        return self._service.delete_appointment(user_id, appointment_id)
