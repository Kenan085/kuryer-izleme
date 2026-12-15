"""Status maşınının unit testləri (baza lazım deyil).

Bütün 9 x 9 = 81 (hazırkı, yeni) cütü yoxlanılır: cədvəldə olanlar icazəlidir,
qalan hamısı qadağandır. Cədvələ yanlış sətir düşsə, bu testlər dərhal tutur.
"""

import itertools

import pytest

from app.errors import Forbidden, RuleViolation
from app.orders import OrderStatus as S
from app.tracking.transitions import (
    TERMINAL,
    TRANSITIONS,
    Actor,
    InvalidTransition,
    allowed_next,
    check_transition,
)

ALL_PAIRS = list(itertools.product(S, S))
ALLOWED = sorted(TRANSITIONS, key=str)
FORBIDDEN = [pair for pair in ALL_PAIRS if pair not in TRANSITIONS]


def check(current, new, actor, failed_attempts=0, max_attempts=3):
    check_transition(current, new, actor, failed_attempts, max_attempts)


def test_expected_transition_table():
    """Cədvəl sənəddəki ilə eynidir (docs/requirements.md). Dəyişəndə bu test də dəyişməlidir."""
    assert TRANSITIONS == {
        (S.CREATED, S.ASSIGNED): Actor.DISPATCHER,
        (S.CREATED, S.CANCELLED): Actor.DISPATCHER,
        (S.ASSIGNED, S.PICKED_UP): Actor.COURIER,
        (S.ASSIGNED, S.CANCELLED): Actor.DISPATCHER,
        (S.PICKED_UP, S.IN_TRANSIT): Actor.COURIER,
        (S.IN_TRANSIT, S.DELIVERED): Actor.COURIER,
        (S.IN_TRANSIT, S.FAILED): Actor.COURIER,
        (S.IN_TRANSIT, S.ON_HOLD): Actor.COURIER,         # ← YENİ
        (S.ON_HOLD, S.IN_TRANSIT): Actor.COURIER,         # ← YENİ
        (S.FAILED, S.IN_TRANSIT): Actor.COURIER,
        (S.FAILED, S.RETURNED): Actor.DISPATCHER,
    }


# R1: cədvəldəki keçidlər düzgün rol ilə icazəlidir
@pytest.mark.parametrize(("current", "new"), ALLOWED)
def test_r1_allowed_transitions_pass(current, new):
    check(current, new, TRANSITIONS[(current, new)])


# R1: cədvəldə olmayan hər keçid qadağandır (55 hal)
@pytest.mark.parametrize(("current", "new"), FORBIDDEN)
@pytest.mark.parametrize("actor", list(Actor))
def test_r1_forbidden_transitions_rejected(current, new, actor):
    with pytest.raises(InvalidTransition):
        check(current, new, actor)


def test_r1_delivered_cannot_go_back_to_in_transit():
    """Tapşırıqdakı nümunə: çatdırılmış sifariş yenidən 'yolda' ola bilməz."""
    with pytest.raises(InvalidTransition, match="son statusdur"):
        check(S.DELIVERED, S.IN_TRANSIT, Actor.COURIER)


# R2: son statuslardan heç bir yerə keçid yoxdur
@pytest.mark.parametrize("terminal", sorted(TERMINAL))
def test_r2_terminal_statuses_have_no_exits(terminal):
    assert allowed_next(terminal) == []
    for new in S:
        with pytest.raises(InvalidTransition):
            check(terminal, new, Actor.DISPATCHER)


# R3: keçidi yanlış rol edə bilməz
@pytest.mark.parametrize(("current", "new"), ALLOWED)
def test_r3_wrong_actor_rejected(current, new):
    wrong = Actor.COURIER if TRANSITIONS[(current, new)] == Actor.DISPATCHER else Actor.DISPATCHER
    with pytest.raises(Forbidden):
        check(current, new, wrong)


# R5: cəhd limiti
def test_r5_retry_allowed_before_limit():
    check(S.FAILED, S.IN_TRANSIT, Actor.COURIER, failed_attempts=2, max_attempts=3)


def test_r5_retry_rejected_after_limit():
    with pytest.raises(RuleViolation, match="cəhdi bitib"):
        check(S.FAILED, S.IN_TRANSIT, Actor.COURIER, failed_attempts=3, max_attempts=3)


def test_r5_return_allowed_after_limit():
    check(S.FAILED, S.RETURNED, Actor.DISPATCHER, failed_attempts=3, max_attempts=3)


def test_allowed_next():
    assert set(allowed_next(S.IN_TRANSIT)) == {S.DELIVERED, S.FAILED, S.ON_HOLD}
    assert set(allowed_next(S.CREATED)) == {S.ASSIGNED, S.CANCELLED}
