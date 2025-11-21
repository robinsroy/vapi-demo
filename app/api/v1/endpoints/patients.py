from typing import List
from fastapi import APIRouter, HTTPException
from app.schemas.api_models import PatientResponse
from app.db.in_memory import db

router = APIRouter()

@router.get("/", response_model=List[PatientResponse])
def read_patients():
    return db.get_patients()

@router.get("/{patient_id}", response_model=PatientResponse)
def read_patient(patient_id: str):
    patient = db.get_patient(patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient
