from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.auth import current_user
from app.auth import role_required
from app.schemas.models import LoginRequest, RegistrationRequest
from app.services import store

router = APIRouter(prefix="/api", tags=["meta"])


@router.post("/auth/login")
def login(payload: LoginRequest):
    credential = payload.credential()
    user = store.authenticate(credential, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    token = store.create_auth_token(user)
    return user | {"token": token}


@router.post("/auth/register")
def register(payload: dict = Body(...)):
    worker_id = payload.get("healthcare_worker_id")
    if isinstance(worker_id, str) and store.healthcare_worker_id_exists(worker_id):
        raise HTTPException(
            status_code=400,
            detail="Healthcare Worker ID already exists. Please log in.",
        )

    try:
        registration = RegistrationRequest.model_validate(payload)
    except ValidationError as exc:
        errors = [
            {**error, "loc": ("body", *error["loc"])}
            for error in exc.errors()
        ]
        raise RequestValidationError(errors, body=payload) from exc

    try:
        user = store.register_healthcare_worker(registration.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"message": "Account created successfully.", "user": user}


@router.get("/auth/me")
def auth_me(user: dict = Depends(current_user)):
    return user


@router.get("/locations/states")
def states():
    return store.list_states()


@router.get("/locations/districts/{state_id}")
def districts(state_id: str):
    return store.list_districts(state_id)


@router.get("/locations/taluks/{district_id}")
def taluks(district_id: str):
    return store.list_taluks(district_id)


@router.get("/stats")
def stats(user: dict = Depends(current_user)):
    return store.dashboard_stats()


@router.get("/reviews/queue")
def review_queue(user: dict = Depends(role_required("doctor", "admin"))):
    from app.routes.screenings import serialize_screening

    return [serialize_screening(doc) for doc in store.review_queue()]
