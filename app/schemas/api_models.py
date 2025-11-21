from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr
from app.models.domain import AppointmentStatus

# Shared properties
class AppointmentBase(BaseModel):
    doctor_id: str
    patient_id: str
    datetime: datetime
    notes: Optional[str] = None

class AppointmentCreate(AppointmentBase):
    pass

class AppointmentUpdate(BaseModel):
    status: Optional[AppointmentStatus] = None
    notes: Optional[str] = None
    datetime: Optional[datetime] = None

class AppointmentResponse(AppointmentBase):
    id: str
    status: AppointmentStatus
    
    class Config:
        from_attributes = True

class DoctorBase(BaseModel):
    name: str
    specialty: str

class DoctorCreate(DoctorBase):
    pass

class DoctorResponse(DoctorBase):
    id: str
    available_slots: List[datetime] = []

    class Config:
        from_attributes = True

class PatientBase(BaseModel):
    name: str
    email: EmailStr
    phone: str

class PatientCreate(PatientBase):
    pass

class PatientResponse(PatientBase):
    id: str

    class Config:
        from_attributes = True
