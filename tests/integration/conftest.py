"""İnteqrasiya testləri üçün fixture-lər: real PostgreSQL və HTTP klient."""

import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine
from app.main import app

ROOT = Path(__file__).resolve().parents[2]

# created -> verilən statusa qədər addımlar: (status, kim edir)
PATH_TO = {
    "assigned": [],
    "picked_up": [("picked_up", "courier")],
    "in_transit": [("picked_up", "courier"), ("in_transit", "courier")],
    "delivered": [("picked_up", "courier"), ("in_transit", "courier"), ("delivered", "courier")],
    "failed": [("picked_up", "courier"), ("in_transit", "courier"), ("failed", "courier")],
}


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    """Test sessiyasının əvvəlində bazanı miqrasiyalarla son versiyaya gətirir."""
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    command.upgrade(cfg, "head")


@pytest.fixture(autouse=True)
def clean_tables():
    """Hər testdən əvvəl cədvəlləri boşaldır ki, testlər bir-birinə təsir etməsin."""
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE status_events, orders, couriers RESTART IDENTITY CASCADE"))


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def make_courier(client):
    def _make() -> dict:
        phone = "+99450" + str(uuid.uuid4().int)[:7]
        resp = client.post("/couriers", json={"full_name": "Kuryer", "phone": phone})
        assert resp.status_code == 201, resp.text
        return resp.json()

    return _make


@pytest.fixture
def make_order(client):
    def _make() -> dict:
        body = {
            "sender_name": "Mağaza",
            "recipient_name": "Müştəri",
            "recipient_phone": "+994501234567",
            "address": "Bakı, Nizami küç. 10",
        }
        resp = client.post("/orders", json=body)
        assert resp.status_code == 201, resp.text
        return resp.json()

    return _make


@pytest.fixture
def assign(client):
    def _assign(order_id: int, courier_id: int):
        return client.post(f"/orders/{order_id}/assign", json={"courier_id": courier_id})

    return _assign


@pytest.fixture
def move(client):
    """Status dəyişikliyi sorğusu. courier_id verilsə kuryer, verilməsə dispetçer edir."""

    def _move(order_id: int, status: str, courier_id: int | None = None, note: str = ""):
        body = {"status": status}
        if courier_id is not None:
            body["courier_id"] = courier_id
        if note:
            body["note"] = note
        return client.post(f"/orders/{order_id}/status", json=body)

    return _move


@pytest.fixture
def order_in(client, make_courier, make_order, assign, move):
    """Verilən statusda olan sifariş qaytarır: (order, courier)."""

    def _order_in(status: str) -> tuple[dict, dict]:
        courier, order = make_courier(), make_order()
        assert assign(order["id"], courier["id"]).status_code == 200
        for step, actor in PATH_TO[status]:
            cid = courier["id"] if actor == "courier" else None
            resp = move(order["id"], step, cid)
            assert resp.status_code == 200, resp.text
        return client.get(f"/orders/{order['id']}").json(), courier

    return _order_in
