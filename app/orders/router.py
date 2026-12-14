from fastapi import APIRouter, status

from app.db import SessionDep
from app.orders import service
from app.orders.models import OrderStatus
from app.orders.schemas import OrderCreate, OrderRead

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(data: OrderCreate, session: SessionDep):
    return service.create_order(session, data)


@router.get("", response_model=list[OrderRead])
def list_orders(
    session: SessionDep, status: OrderStatus | None = None, courier_id: int | None = None
):
    return service.list_orders(session, status=status, courier_id=courier_id)


@router.get("/{order_id}", response_model=OrderRead)
def get_order(order_id: int, session: SessionDep):
    return service.get_order(session, order_id)
