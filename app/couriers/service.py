from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.couriers.models import Courier
from app.couriers.schemas import CourierCreate
from app.errors import Conflict, NotFound


def create_courier(session: Session, data: CourierCreate) -> Courier:
    courier = Courier(full_name=data.full_name, phone=data.phone, is_active=True)
    session.add(courier)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise Conflict(f"Bu telefon nömrəsi ilə kuryer artıq var: {data.phone}") from exc
    return courier


def get_courier(session: Session, courier_id: int, lock: bool = False) -> Courier:
    """lock=True: kuryer sətrini tranzaksiyanın sonunadək kilidləyir (SELECT ... FOR UPDATE)."""
    courier = session.get(Courier, courier_id, with_for_update=lock)
    if courier is None:
        raise NotFound(f"Kuryer tapılmadı: {courier_id}")
    return courier


def list_couriers(session: Session) -> list[Courier]:
    return list(session.scalars(select(Courier).order_by(Courier.id)))


def set_active(session: Session, courier_id: int, is_active: bool) -> Courier:
    courier = get_courier(session, courier_id)
    courier.is_active = is_active
    session.commit()
    return courier
