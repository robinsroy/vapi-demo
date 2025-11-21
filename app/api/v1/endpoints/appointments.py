from typing import List
from fastapi import APIRouter, HTTPException
from app.schemas.api_models import AppointmentCreate, AppointmentResponse
from app.services.appointment_service import appointment_service

router = APIRouter()

@router.post("/", response_model=AppointmentResponse)
def create_appointment(appointment_in: AppointmentCreate):
    return appointment_service.create_appointment(appointment_in)

@router.get("/", response_model=List[AppointmentResponse])
def read_appointments():
    return appointment_service.get_appointments()

@router.get("/{appointment_id}", response_model=AppointmentResponse)
def read_appointment(appointment_id: str):
    appointment = appointment_service.get_appointment(appointment_id)
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return appointment
