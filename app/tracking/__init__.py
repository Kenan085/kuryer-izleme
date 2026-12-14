"""tracking modulu: status maşını, kuryer təyinatı və status tarixçəsi.
Layihənin "çətin hissəsi" buradadır (transitions.py).

Açıq interfeys:
    assign_courier(session, order_id, courier_id) -> Order
    change_status(session, order_id, new, courier_id=None, note="") -> Order
    history(session, order_id) -> list[StatusEvent]
"""

from app.tracking.service import ConcurrentUpdate, assign_courier, change_status, history
from app.tracking.transitions import TERMINAL, TRANSITIONS, Actor, InvalidTransition

__all__ = [
    "TERMINAL",
    "TRANSITIONS",
    "Actor",
    "ConcurrentUpdate",
    "InvalidTransition",
    "assign_courier",
    "change_status",
    "history",
]
