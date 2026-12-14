from fastapi import APIRouter, status

from app.couriers import service
from app.couriers.schemas import CourierCreate, CourierRead, CourierUpdate
from app.db import SessionDep

router = APIRouter(prefix="/couriers", tags=["couriers"])


@router.post("", response_model=CourierRead, status_code=status.HTTP_201_CREATED)
def create_courier(data: CourierCreate, session: SessionDep):
    return service.create_courier(session, data)


@router.get("", response_model=list[CourierRead])
def list_couriers(session: SessionDep):
    return service.list_couriers(session)


@router.get("/{courier_id}", response_model=CourierRead)
def get_courier(courier_id: int, session: SessionDep):
    return service.get_courier(session, courier_id)


@router.patch("/{courier_id}", response_model=CourierRead)
def update_courier(courier_id: int, data: CourierUpdate, session: SessionDep):
    return service.set_active(session, courier_id, data.is_active)
