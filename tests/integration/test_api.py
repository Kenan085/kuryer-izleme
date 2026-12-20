"""API-nin qalan hissəsi: kuryerlər, sifarişlər, izləmə, /health, veb səhifələr."""

from app.config import settings


def test_health_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok", "version": settings.app_version}
    assert "X-Request-ID" in resp.headers


def test_health_database_down(client, monkeypatch):
    class BrokenEngine:
        def connect(self):
            raise ConnectionError("baza yoxdur")

    monkeypatch.setattr("app.main.engine", BrokenEngine())
    resp = client.get("/health")
    assert resp.status_code == 503
    assert resp.json() == {"status": "error", "database": "down", "version": settings.app_version}


def test_create_and_list_couriers(client, make_courier):
    courier = make_courier()
    assert courier["is_active"] is True
    assert client.get("/couriers").json() == [courier]


def test_duplicate_courier_phone_rejected(client):
    body = {"full_name": "A", "phone": "+994501112233"}
    assert client.post("/couriers", json=body).status_code == 201
    assert client.post("/couriers", json=body).status_code == 409


def test_invalid_phone_rejected(client):
    resp = client.post("/couriers", json={"full_name": "A", "phone": "abc"})
    assert resp.status_code == 422


def test_deactivate_courier(client, make_courier):
    courier = make_courier()
    resp = client.patch(f"/couriers/{courier['id']}", json={"is_active": False})
    assert resp.json()["is_active"] is False


def test_unknown_courier_404(client):
    assert client.get("/couriers/999").status_code == 404


def test_new_order_has_tracking_code_and_created_status(make_order):
    order = make_order()
    assert order["status"] == "created"
    assert order["tracking_code"].startswith("KZ-")
    assert len(order["tracking_code"]) == 11
    assert order["courier_id"] is None


def test_order_address_too_short_rejected(client):
    body = {
        "sender_name": "A",
        "recipient_name": "B",
        "recipient_phone": "+994501234567",
        "address": "x",
    }
    assert client.post("/orders", json=body).status_code == 422


def test_filter_orders_by_status(client, make_order, move):
    first, second = make_order(), make_order()
    move(first["id"], "cancelled", note="Müştəri imtina etdi")
    ids = [o["id"] for o in client.get("/orders", params={"status": "cancelled"}).json()]
    assert ids == [first["id"]]
    assert second["id"] not in ids


def test_unknown_order_404(client, move, assign):
    assert client.get("/orders/999").status_code == 404
    assert move(999, "cancelled").status_code == 404
    assert client.get("/orders/999/history").status_code == 404


def test_assign_to_unknown_courier_404(make_order, assign):
    assert assign(make_order()["id"], 999).status_code == 404


def test_assigned_status_only_via_assign_endpoint(make_order, move):
    assert move(make_order()["id"], "assigned").status_code == 422


def test_unknown_status_value_rejected(make_order, move):
    assert move(make_order()["id"], "lost_in_space").status_code == 422


def test_public_tracking(client, order_in):
    order, _ = order_in("in_transit")
    resp = client.get(f"/track/{order['tracking_code'].lower()}")  # kiçik hərflə də işləyir
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "in_transit"
    assert len(body["history"]) == 3
    assert "recipient_phone" not in body  # şəxsi məlumat göstərilmir


def test_public_tracking_unknown_code(client):
    assert client.get("/track/KZ-NOPE1234").status_code == 404


def test_transitions_endpoint(client):
    rows = client.get("/transitions").json()
    assert {"from_status": "delivered", "to_status": "in_transit", "actor": "courier"} not in rows
    assert len(rows) == 11


def test_web_pages_served(client):
    for path in ("/", "/dispetcer", "/kuryer", "/izle"):
        resp = client.get(path)
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]


def test_each_role_has_its_own_page(client):
    assert "Dispetçer paneli" in client.get("/dispetcer").text
    assert "Kuryer səhifəsi" in client.get("/kuryer").text
    home = client.get("/").text
    for link in ('href="/dispetcer"', 'href="/kuryer"', 'href="/izle"'):
        assert link in home


def test_static_files_served(client):
    css = client.get("/static/common.css")
    assert css.status_code == 200
    assert "text/css" in css.headers["content-type"]
    js = client.get("/static/common.js")
    assert js.status_code == 200
    assert "javascript" in js.headers["content-type"]
    assert client.get("/static/yoxdur.js").status_code == 404
