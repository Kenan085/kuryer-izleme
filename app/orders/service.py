import secrets

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import NotFound
from app.orders.models import ACTIVE_STATUSES, Order, OrderStatus
from app.orders.schemas import OrderCreate

# Qarışdırıla bilən simvollar (0/O, 1/I) çıxarılıb ki, müştəri kodu səhv yazmasın
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _new_tracking_code() -> str:
    return "KZ-" + "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))


def create_order(session: Session, data: OrderCreate) -> Order:
    # 32^8 ≈ 1 trilyon variant: təkrar demək olar ki, olmur, amma olsa yenidən cəhd edirik
    for _ in range(5):
        order = Order(
            tracking_code=_new_tracking_code(),
            sender_name=data.sender_name,
            recipient_name=data.recipient_name,
            recipient_phone=data.recipient_phone,
            address=data.address,
            status=OrderStatus.CREATED.value,
        )
        session.add(order)
        try:
            session.commit()
            return order
        except IntegrityError:
            session.rollback()
    raise RuntimeError("İzləmə kodu yaradıla bilmədi")


def get_order(session: Session, order_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None:
        raise NotFound(f"Sifariş tapılmadı: {order_id}")
    return order


def get_by_tracking_code(session: Session, code: str) -> Order:
    order = session.scalar(select(Order).where(Order.tracking_code == code.upper()))
    if order is None:
        raise NotFound(f"Bu izləmə kodu ilə sifariş tapılmadı: {code}")
    return order


def list_orders(
    session: Session, status: OrderStatus | None = None, courier_id: int | None = None
) -> list[Order]:
    query = select(Order).order_by(Order.id.desc())
    if status is not None:
        query = query.where(Order.status == status.value)
    if courier_id is not None:
        query = query.where(Order.courier_id == courier_id)
    return list(session.scalars(query))


def count_active_for_courier(session: Session, courier_id: int) -> int:
    query = select(func.count()).where(
        Order.courier_id == courier_id,
        Order.status.in_([s.value for s in ACTIVE_STATUSES]),
    )
    return session.scalar(query) or 0


def compare_and_set_status(
    session: Session,
    order_id: int,
    expected: OrderStatus,
    new: OrderStatus,
    *,
    courier_id: int | None = None,
    increment_failed: bool = False,
) -> bool:
    """Statusu YALNIZ hazırkı status hələ də `expected`-dirsə dəyişir (R7).

    UPDATE ... WHERE id = :id AND status = :expected
    İki sorğu eyni anda gəlsə, baza onları növbəyə düzür: ikincisi gözləyir,
    birinci commit edəndən sonra WHERE şərti artıq ödənmir və 0 sətir dəyişir.
    Commit etmir: çağıran tərəf tarixçə ilə birlikdə commit edir.
    """
    values: dict = {"status": new.value, "updated_at": func.now()}
    if courier_id is not None:
        values["courier_id"] = courier_id
    if increment_failed:
        values["failed_attempts"] = Order.failed_attempts + 1

    result = session.execute(
        update(Order)
        .where(Order.id == order_id, Order.status == expected.value)
        .values(**values)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1
