import pytest
from fastapi.testclient import TestClient
from main import app, Base, engine

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_health():
    res = client.get('/health')
    assert res.status_code == 200
    assert res.json()['status'] == 'ok'
    assert res.json()['service'] == 'order-service'


def test_list_orders_empty():
    res = client.get('/orders')
    assert res.status_code == 200
    assert res.json()['total'] == 0
    assert res.json()['orders'] == []


def test_create_order():
    res = client.post('/orders', json={
        'user_id': 1,
        'product_id': 1,
        'quantity': 2,
        'total': 199.98
    })
    assert res.status_code == 201
    data = res.json()
    assert data['user_id'] == 1
    assert data['status'] == 'pending'
    assert data['total'] == 199.98


def test_create_order_missing_fields():
    res = client.post('/orders', json={'user_id': 1})
    assert res.status_code == 422


def test_get_order():
    created = client.post('/orders', json={
        'user_id': 1, 'product_id': 2, 'quantity': 1, 'total': 99.99
    }).json()
    res = client.get(f"/orders/{created['id']}")
    assert res.status_code == 200
    assert res.json()['id'] == created['id']


def test_get_order_not_found():
    res = client.get('/orders/99999')
    assert res.status_code == 404


def test_update_order_status():
    created = client.post('/orders', json={
        'user_id': 1, 'product_id': 1, 'quantity': 1, 'total': 50.0
    }).json()
    res = client.put(f"/orders/{created['id']}/status", json={'status': 'confirmed'})
    assert res.status_code == 200
    assert res.json()['status'] == 'confirmed'


def test_get_orders_by_user():
    client.post('/orders', json={'user_id': 5, 'product_id': 1, 'quantity': 1, 'total': 10.0})
    client.post('/orders', json={'user_id': 5, 'product_id': 2, 'quantity': 1, 'total': 20.0})
    res = client.get('/orders/user/5')
    assert res.status_code == 200
    assert res.json()['total'] == 2
