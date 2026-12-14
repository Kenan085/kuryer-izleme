"""orders modulu: sifarişlər. `orders` cədvəlinə YALNIZ bu modul yazır.

Açıq interfeys (digər modullar YALNIZ bunlardan istifadə edir):
    get_order(session, order_id) -> Order
    get_by_tracking_code(session, code) -> Order
    count_active_for_courier(session, courier_id) -> int
    compare_and_set_status(session, order_id, expected, new, ...) -> bool
    OrderStatus, ACTIVE_STATUSES
"""

from app.orders.models import ACTIVE_STATUSES, Order, OrderStatus
from app.orders.service import (
    compare_and_set_status,
    count_active_for_courier,
    get_by_tracking_code,
    get_order,
)

__all__ = [
    "ACTIVE_STATUSES",
    "Order",
    "OrderStatus",
    "compare_and_set_status",
    "count_active_for_courier",
    "get_by_tracking_code",
    "get_order",
]
