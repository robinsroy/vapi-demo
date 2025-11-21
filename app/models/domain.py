from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, EmailStr

class AppointmentStatus(str, Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class Doctor(BaseModel):
    id: str
    name: str
    specialty: str
    available_slots: list[datetime] = []

class Patient(BaseModel):
    id: str
    name: str
    email: EmailStr
    phone: str

class Appointment(BaseModel):
    id: str
    doctor_id: str
    patient_id: str
    datetime: datetime
    status: AppointmentStatus = AppointmentStatus.SCHEDULED
    notes: Optional[str] = None
