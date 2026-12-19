import structlog
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import couriers, orders
from app.config import settings
from app.errors import Conflict, Forbidden, RuleViolation
from app.orders import Order, OrderStatus
from app.tracking.models import StatusEvent
from app.tracking.transitions import Actor, check_transition

log = structlog.get_logger(__name__)


class ConcurrentUpdate(Conflict):
    code = "concurrent_update"


def _apply(
    session: Session,
    order: Order,
    new: OrderStatus,
    actor: Actor,
    *,
    courier_id: int | None = None,
    note: str = "",
    set_courier: bool = False,
) -> Order:
    """Status maşınının qaydasını yoxlayır, statusu şərtli dəyişir və tarixçəyə yazır."""
    current = OrderStatus(order.status)
    check_transition(current, new, actor, order.failed_attempts, settings.max_delivery_attempts)

    changed = orders.compare_and_set_status(
        session,
        order.id,
        expected=current,
        new=new,
        courier_id=courier_id if set_courier else None,
        increment_failed=(new == OrderStatus.FAILED),
    )
    if not changed:  # R7: bu arada başqa sorğu statusu dəyişib
        session.rollback()
        raise ConcurrentUpdate("Sifarişin statusu bu arada dəyişib. Səhifəni yeniləyin.")

    session.add(
        StatusEvent(
            order_id=order.id,
            from_status=current.value,
            to_status=new.value,
            actor=actor.value,
            courier_id=courier_id,
            note=note,
        )
    )
    session.commit()  # status və tarixçə BİR tranzaksiyada
    session.refresh(order)
    log.info(
        "status_changed",
        order_id=order.id,
        from_status=current.value,
        to_status=new.value,
        actor=actor.value,
    )
    return order


def assign_courier(session: Session, order_id: int, courier_id: int) -> Order:
    order = orders.get_order(session, order_id)
    # Kuryer sətrini kilidləyirik: eyni kuryerə eyni anda təyinatlar növbəyə düzülür,
    # ona görə limit (R4) paralel sorğularda da aşılmır.
    courier = couriers.get_courier(session, courier_id, lock=True)
    if not courier.is_active:
        session.rollback()
        raise RuleViolation("Kuryer aktiv deyil.")
    active = orders.count_active_for_courier(session, courier.id)
    if active >= settings.max_active_orders_per_courier:
        session.rollback()
        raise RuleViolation(
            f"Kuryerin artıq {active} aktiv sifarişi var "
            f"(limit: {settings.max_active_orders_per_courier})."
        )
    return _apply(
        session,
        order,
        OrderStatus.ASSIGNED,
        Actor.DISPATCHER,
        courier_id=courier.id,
        set_courier=True,
    )


def change_status(
    session: Session,
    order_id: int,
    new: OrderStatus,
    courier_id: int | None = None,
    note: str = "",
) -> Order:
    if new == OrderStatus.ASSIGNED:
        raise RuleViolation("Kuryer təyin etmək üçün /orders/{id}/assign istifadə edin.")

    order = orders.get_order(session, order_id)

    if new == OrderStatus.CANCELLED and not note.strip():
        raise RuleViolation("Ləğv üçün səbəb yazılmalıdır.")

    actor = Actor.COURIER if courier_id is not None else Actor.DISPATCHER

    if actor == Actor.COURIER and order.courier_id != courier_id:  # R3
        raise Forbidden("Bu sifariş sizə təyin olunmayıb.")

    return _apply(session, order, new, actor, courier_id=courier_id, note=note)


def history(session: Session, order_id: int) -> list[StatusEvent]:
    orders.get_order(session, order_id)  # yoxdursa 404
    query = (
        select(StatusEvent)
        .where(StatusEvent.order_id == order_id)
        .order_by(StatusEvent.created_at, StatusEvent.id)
    )
    return list(session.scalars(query))
