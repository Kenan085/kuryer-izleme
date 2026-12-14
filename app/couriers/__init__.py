"""couriers modulu: kuryerlər və onların aktivliyi.

Açıq interfeys (digər modullar YALNIZ bunlardan istifadə edir):
    get_courier(session, courier_id, lock=False) -> Courier
"""

from app.couriers.models import Courier
from app.couriers.service import get_courier

__all__ = ["Courier", "get_courier"]
