import uuid
from typing import List, Optional
from app.models.domain import Appointment, AppointmentStatus
from app.schemas.api_models import AppointmentCreate
from app.db.in_memory import db

class AppointmentService:
    def create_appointment(self, appointment_in: AppointmentCreate) -> Appointment:
        appointment = Appointment(
            id=str(uuid.uuid4()),
            doctor_id=appointment_in.doctor_id,
            patient_id=appointment_in.patient_id,
            datetime=appointment_in.datetime,
            status=AppointmentStatus.SCHEDULED,
            notes=appointment_in.notes
        )
        return db.create_appointment(appointment)

    def get_appointments(self) -> List[Appointment]:
        return db.get_appointments()

    def get_appointment(self, appointment_id: str) -> Optional[Appointment]:
        return db.get_appointment(appointment_id)

appointment_service = AppointmentService()
