from fastapi import APIRouter

from app import orders
from app.db import SessionDep
from app.orders.schemas import OrderRead
from app.tracking import service
from app.tracking.schemas import (
    AssignRequest,
    PublicTracking,
    StatusChangeRequest,
    StatusEventRead,
    TransitionRead,
)
from app.tracking.transitions import TRANSITIONS

router = APIRouter(tags=["tracking"])


@router.post("/orders/{order_id}/assign", response_model=OrderRead)
def assign_courier(order_id: int, data: AssignRequest, session: SessionDep):
    return service.assign_courier(session, order_id, data.courier_id)


@router.post("/orders/{order_id}/status", response_model=OrderRead)
def change_status(order_id: int, data: StatusChangeRequest, session: SessionDep):
    return service.change_status(session, order_id, data.status, data.courier_id, data.note)


@router.get("/orders/{order_id}/history", response_model=list[StatusEventRead])
def get_history(order_id: int, session: SessionDep):
    return service.history(session, order_id)


@router.get("/transitions", response_model=list[TransitionRead])
def list_transitions():
    """Status maşınının bütün icazəli keçidləri (UI düymələri bundan qurulur)."""
    return [
        TransitionRead(from_status=old, to_status=new, actor=actor)
        for (old, new), actor in TRANSITIONS.items()
    ]


@router.get("/track/{tracking_code}", response_model=PublicTracking)
def public_tracking(tracking_code: str, session: SessionDep):
    """Müştəri üçün: izləmə kodu ilə status və zaman xətti."""
    order = orders.get_by_tracking_code(session, tracking_code)
    return PublicTracking(
        tracking_code=order.tracking_code,
        status=order.status,
        created_at=order.created_at,
        history=[StatusEventRead.model_validate(e) for e in service.history(session, order.id)],
    )
