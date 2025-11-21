from fastapi import APIRouter
from app.api.v1.endpoints import appointments, doctors, patients, vapi_webhook

api_router = APIRouter()
api_router.include_router(appointments.router, prefix="/appointments", tags=["appointments"])
api_router.include_router(doctors.router, prefix="/doctors", tags=["doctors"])
api_router.include_router(patients.router, prefix="/patients", tags=["patients"])
api_router.include_router(vapi_webhook.router, tags=["vapi"])
