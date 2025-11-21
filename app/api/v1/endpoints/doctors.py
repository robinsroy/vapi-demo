from typing import List
from fastapi import APIRouter, HTTPException
from app.schemas.api_models import DoctorResponse
from app.db.in_memory import db

router = APIRouter()

@router.get("/", response_model=List[DoctorResponse])
def read_doctors():
    return db.get_doctors()

@router.get("/{doctor_id}", response_model=DoctorResponse)
def read_doctor(doctor_id: str):
    doctor = db.get_doctor(doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return doctor
