from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.constants import DISCLAIMER
from app.schemas.models import DoctorReviewIn, PatientCreate
from app.services import store
from app.auth import role_required

router = APIRouter(prefix="/api/patients", tags=["patients"])


def _patient_or_404(patient_id: str) -> dict:
    patient = store.get_patient(patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    return patient


@router.post("")
def create_patient(payload: PatientCreate, user: dict = Depends(role_required("healthcare_worker", "admin"))):
    return store.create_patient(payload.model_dump())


@router.get("")
def list_patients(user: dict = Depends(role_required("healthcare_worker", "doctor", "admin"))):
    return store.list_patients()


@router.get("/{patient_id}")
def get_patient(patient_id: str, user: dict = Depends(role_required("healthcare_worker", "doctor", "admin"))):
    return _patient_or_404(patient_id)


@router.get("/{patient_id}/history")
def patient_history(patient_id: str, user: dict = Depends(role_required("healthcare_worker", "doctor", "admin"))):
    _patient_or_404(patient_id)
    return {
        "patient_id": patient_id,
        "history": store.patient_history(patient_id),
        "disclaimer": DISCLAIMER,
    }
