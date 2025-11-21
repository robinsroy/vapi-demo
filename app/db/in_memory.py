from datetime import datetime, timedelta
from typing import Dict, List, Optional
import uuid
from app.models.domain import Doctor, Patient, Appointment, AppointmentStatus

class InMemoryDB:
    def __init__(self):
        self.doctors: Dict[str, Doctor] = {}
        self.patients: Dict[str, Patient] = {}
        self.appointments: Dict[str, Appointment] = {}
        self._init_demo_data()

    def _init_demo_data(self):
        # Create Doctors
        doc1_id = str(uuid.uuid4())
        doc2_id = str(uuid.uuid4())
        
        # Helper to create datetime for today at specific hour
        def get_time(hour_str):
            # Parse "10:00 AM" to today's date with that time
            t = datetime.strptime(hour_str, "%I:%M %p").time()
            return datetime.combine(datetime.now().date(), t)

        # Dr. Smith: ["10:00 AM", "2:00 PM", "4:00 PM"]
        self.doctors[doc1_id] = Doctor(
            id=doc1_id,
            name="Dr. Smith",
            specialty="General Practice",
            available_slots=[
                get_time("10:00 AM"),
                get_time("02:00 PM"),
                get_time("04:00 PM"),
            ]
        )
        
        # Dr. Jones: ["9:00 AM", "11:00 AM"]
        self.doctors[doc2_id] = Doctor(
            id=doc2_id,
            name="Dr. Jones",
            specialty="Pediatrics",
            available_slots=[
                get_time("09:00 AM"),
                get_time("11:00 AM"),
            ]
        )

        # Create Patients
        pat1_id = str(uuid.uuid4())
        self.patients[pat1_id] = Patient(
            id=pat1_id,
            name="John Doe",
            email="john@example.com",
            phone="+1234567890"
        )

    def get_doctors(self) -> List[Doctor]:
        return list(self.doctors.values())

    def get_doctor(self, doctor_id: str) -> Optional[Doctor]:
        return self.doctors.get(doctor_id)

    def get_patients(self) -> List[Patient]:
        return list(self.patients.values())

    def get_patient(self, patient_id: str) -> Optional[Patient]:
        return self.patients.get(patient_id)

    def create_appointment(self, appointment: Appointment) -> Appointment:
        self.appointments[appointment.id] = appointment
        return appointment

    def get_appointments(self) -> List[Appointment]:
        return list(self.appointments.values())

    def get_appointment(self, appointment_id: str) -> Optional[Appointment]:
        return self.appointments.get(appointment_id)

db = InMemoryDB()
