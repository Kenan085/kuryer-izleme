"""ÇƏTİN HİSSƏ: status maşını real baza və API üzərindən.

Hər test docs/requirements.md-dəki bir qaydaya (R1–R7) uyğundur.
"""

import threading

import pytest
from sqlalchemy import text

from app.db import SessionLocal, engine
from app.errors import Conflict, RuleViolation
from app.orders import OrderStatus
from app.tracking import assign_courier, change_status


def test_happy_path_to_delivered(order_in, client):
    order, courier = order_in("delivered")
    assert order["status"] == "delivered"
    assert order["courier_id"] == courier["id"]


# R1: tapşırıqdakı nümunə: çatdırılmış sifariş yenidən "yolda" ola bilməz
def test_r1_delivered_cannot_become_in_transit(order_in, move):
    order, courier = order_in("delivered")
    resp = move(order["id"], "in_transit", courier["id"])
    assert resp.status_code == 409
    assert resp.json()["error"] == "invalid_transition"


# R1: addım atlamaq olmaz (assigned -> delivered)
def test_r1_cannot_skip_steps(order_in, move):
    order, courier = order_in("assigned")
    resp = move(order["id"], "delivered", courier["id"])
    assert resp.status_code == 409


# R1: götürülmüş sifarişi ləğv etmək olmaz
def test_r1_cannot_cancel_after_pickup(order_in, move):
    order, _ = order_in("picked_up")
    assert move(order["id"], "cancelled", note="Müştəri imtina etdi").status_code == 409


# R2: son statuslar dəyişmir
@pytest.mark.parametrize("target", ["created", "in_transit", "cancelled", "failed"])
def test_r2_cancelled_is_final(make_order, move, target):
    order = make_order()
    assert move(order["id"], "cancelled", note="Müştəri imtina etdi").status_code == 200
    assert move(order["id"], target).status_code in (409, 422)


# R3: başqa kuryer sifarişin statusunu dəyişə bilməz
def test_r3_other_courier_forbidden(order_in, make_courier, move):
    order, _ = order_in("assigned")
    stranger = make_courier()
    resp = move(order["id"], "picked_up", stranger["id"])
    assert resp.status_code == 403


# R3: dispetçer kuryerin yerinə "götürdüm" deyə bilməz
def test_r3_dispatcher_cannot_do_courier_step(order_in, move):
    order, _ = order_in("assigned")
    assert move(order["id"], "picked_up").status_code == 403


# R4: aktiv olmayan kuryerə sifariş təyin olunmur
def test_r4_inactive_courier_cannot_be_assigned(client, make_courier, make_order, assign):
    courier, order = make_courier(), make_order()
    client.patch(f"/couriers/{courier['id']}", json={"is_active": False})
    resp = assign(order["id"], courier["id"])
    assert resp.status_code == 422
    assert "aktiv deyil" in resp.json()["detail"]


# R4: kuryerin 3-dən çox aktiv sifarişi ola bilməz
def test_r4_courier_limit(make_courier, make_order, assign):
    courier = make_courier()
    for _ in range(3):
        assert assign(make_order()["id"], courier["id"]).status_code == 200
    resp = assign(make_order()["id"], courier["id"])
    assert resp.status_code == 422
    assert "limit" in resp.json()["detail"]


# R4: çatdırılmış sifariş limitə sayılmır
def test_r4_delivered_orders_do_not_count(order_in, make_order, assign, move):
    order, courier = order_in("delivered")
    for _ in range(3):
        assert assign(make_order()["id"], courier["id"]).status_code == 200


# R4 + paralellik: eyni anda 10 təyinat, limitdən artıq keçmir
def test_r4_concurrent_assignments_respect_limit(make_courier, make_order):
    courier = make_courier()
    order_ids = [make_order()["id"] for _ in range(10)]
    results = _run_parallel(
        [lambda s, oid=oid: assign_courier(s, oid, courier["id"]) for oid in order_ids]
    )
    assert results.count("ok") == 3
    assert results.count("error") == 7


# R5: 3 uğursuz cəhddən sonra təkrar cəhd yoxdur, yalnız qaytarma
def test_r5_max_three_attempts_then_return(order_in, move, client):
    order, courier = order_in("failed")  # 1-ci uğursuz cəhd
    cid = courier["id"]
    for _ in range(2):  # 2-ci və 3-cü cəhd
        assert move(order["id"], "in_transit", cid).status_code == 200
        assert move(order["id"], "failed", cid).status_code == 200

    retry = move(order["id"], "in_transit", cid)
    assert retry.status_code == 422
    assert client.get(f"/orders/{order['id']}").json()["failed_attempts"] == 3

    assert move(order["id"], "returned").status_code == 200


# R6: hər keçid tarixçəyə yazılır (kim, nədən, nəyə)
def test_r6_every_transition_is_recorded(order_in, client):
    order, courier = order_in("delivered")
    history = client.get(f"/orders/{order['id']}/history").json()
    assert [(h["from_status"], h["to_status"], h["actor"]) for h in history] == [
        ("created", "assigned", "dispatcher"),
        ("assigned", "picked_up", "courier"),
        ("picked_up", "in_transit", "courier"),
        ("in_transit", "delivered", "courier"),
    ]


# R6: rədd olunan keçid tarixçəyə yazılmır
def test_r6_rejected_transition_not_recorded(order_in, move, client):
    order, courier = order_in("delivered")
    move(order["id"], "in_transit", courier["id"])
    assert len(client.get(f"/orders/{order['id']}/history").json()) == 4


# R7: eyni anda gələn keçidlərdən yalnız biri keçir
def test_r7_concurrent_status_changes_only_one_wins(order_in):
    order, courier = order_in("in_transit")
    targets = [OrderStatus.DELIVERED, OrderStatus.FAILED] * 5  # 10 paralel sorğu
    results = _run_parallel(
        [lambda s, t=t: change_status(s, order["id"], t, courier["id"]) for t in targets]
    )
    assert results.count("ok") == 1
    assert results.count("error") == 9

    with engine.connect() as conn:
        events = conn.execute(
            text(
                "SELECT count(*) FROM status_events "
                "WHERE order_id = :id AND from_status = 'in_transit'"
            ),
            {"id": order["id"]},
        ).scalar()
    assert events == 1  # tarixçədə də yalnız bir keçid var


# R7: real ssenari: dispetçer "ləğv et", kuryer "götürdüm" EYNİ ANDA basır
def test_r7_cancel_vs_pickup_race(order_in, client):
    order, courier = order_in("assigned")
    results = _run_parallel(
        [
            lambda s: change_status(
                s, order["id"], OrderStatus.CANCELLED, note="Müştəri imtina etdi"
            ),
            lambda s: change_status(s, order["id"], OrderStatus.PICKED_UP, courier["id"]),
        ]
    )
    assert sorted(results) == ["error", "ok"]

    final = client.get(f"/orders/{order['id']}").json()["status"]
    history = client.get(f"/orders/{order['id']}/history").json()
    assert final in ("cancelled", "picked_up")
    assert history[-1]["to_status"] == final  # tarixçə son statusla uyğundur
    assert len(history) == 2  # assigned + qalib gələn keçid


def _run_parallel(actions) -> list[str]:
    """Hər action ayrıca sessiya/bağlantıda, hamısı EYNİ ANDA başlayır."""
    barrier = threading.Barrier(len(actions))
    results: list[str] = []
    lock = threading.Lock()

    def run(action):
        with SessionLocal() as session:
            barrier.wait()
            try:
                action(session)
                outcome = "ok"
            except (Conflict, RuleViolation):
                outcome = "error"
        with lock:
            results.append(outcome)

    threads = [threading.Thread(target=run, args=(a,)) for a in actions]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


# on_hold: gözlət -> davam et -> çatdır
def test_on_hold_and_resume(order_in, move):
    order, courier = order_in("in_transit")
    cid = courier["id"]
    assert move(order["id"], "on_hold", cid).status_code == 200
    assert move(order["id"], "delivered", cid).status_code == 409  # gözləmədən birbaşa olmaz
    assert move(order["id"], "in_transit", cid).status_code == 200
    assert move(order["id"], "delivered", cid).status_code == 200


# on_hold-u yalnız kuryer edə bilər
def test_dispatcher_cannot_put_on_hold(order_in, move):
    order, _ = order_in("in_transit")
    assert move(order["id"], "on_hold").status_code == 403


# Ləğv səbəbi məcburidir
def test_cancel_requires_reason(make_order, move):
    order = make_order()
    resp = move(order["id"], "cancelled")
    assert resp.status_code == 422
    assert "səbəb" in resp.json()["detail"]


# Yalnız boşluqdan ibarət səbəb də qəbul olunmur
def test_cancel_reason_only_spaces_rejected(make_order, move):
    order = make_order()
    assert move(order["id"], "cancelled", note="   ").status_code == 422


# Səbəb tarixçədə saxlanır
def test_cancel_reason_saved_in_history(make_order, move, client):
    order = make_order()
    assert move(order["id"], "cancelled", note="Müştəri imtina etdi").status_code == 200
    history = client.get(f"/orders/{order['id']}/history").json()
    assert history[-1]["note"] == "Müştəri imtina etdi"
