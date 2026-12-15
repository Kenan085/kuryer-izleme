"""STATUS MAŞINI: layihənin çətin hissəsi.

Bütün icazəli keçidlər bir lüğətdədir: (hazırkı, yeni) -> kim edə bilər.
Lüğətdə olmayan hər keçid qadağandır. Yeni keçid əlavə etmək = bir sətir əlavə etmək.

Bu fayl bazadan xəbərsizdir: tests/unit/test_transitions.py onu bazasız yoxlayır.
"""

from enum import StrEnum

from app.errors import Conflict, Forbidden, RuleViolation
from app.orders import OrderStatus as S


class Actor(StrEnum):
    DISPATCHER = "dispatcher"
    COURIER = "courier"


TRANSITIONS: dict[tuple[S, S], Actor] = {
    (S.CREATED, S.ASSIGNED): Actor.DISPATCHER,
    (S.CREATED, S.CANCELLED): Actor.DISPATCHER,
    (S.ASSIGNED, S.PICKED_UP): Actor.COURIER,
    (S.ASSIGNED, S.CANCELLED): Actor.DISPATCHER,
    (S.PICKED_UP, S.IN_TRANSIT): Actor.COURIER,
    (S.IN_TRANSIT, S.DELIVERED): Actor.COURIER,

    (S.IN_TRANSIT, S.FAILED): Actor.COURIER,
    (S.IN_TRANSIT, S.ON_HOLD): Actor.COURIER,             # ← YENİ
    (S.ON_HOLD, S.IN_TRANSIT): Actor.COURIER,  # davam    # ← YENİ
    (S.FAILED, S.IN_TRANSIT): Actor.COURIER,  # təkrar cəhd
    (S.FAILED, S.RETURNED): Actor.DISPATCHER,
}

# Son statuslar: bunlardan heç bir keçid yoxdur (R2)
TERMINAL: frozenset[S] = frozenset({S.DELIVERED, S.RETURNED, S.CANCELLED})


class InvalidTransition(Conflict):
    code = "invalid_transition"


def allowed_next(current: S) -> list[S]:
    """Hazırkı statusdan keçmək mümkün olan statuslar (UI düymələri üçün)."""
    return [new for (old, new) in TRANSITIONS if old == current]


def check_transition(
    current: S, new: S, actor: Actor, failed_attempts: int, max_attempts: int
) -> None:
    """Keçid icazəlidirsə heç nə etmir, deyilsə xəta atır."""
    if current in TERMINAL:  # R2
        raise InvalidTransition(f"'{current}' son statusdur, onu dəyişmək olmaz.")

    required_actor = TRANSITIONS.get((current, new))
    if required_actor is None:  # R1
        raise InvalidTransition(f"'{current}' statusundan '{new}' statusuna keçid yoxdur.")

    if actor != required_actor:  # R3 (rol hissəsi)
        raise Forbidden(f"'{current}' -> '{new}' keçidini yalnız {required_actor} edə bilər.")

    if current == S.FAILED and new == S.IN_TRANSIT and failed_attempts >= max_attempts:  # R5
        raise RuleViolation(
            f"{max_attempts} çatdırılma cəhdi bitib. Sifariş yalnız 'returned' ola bilər."
        )
