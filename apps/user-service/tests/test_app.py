import pytest
import json
from app import app, db, User


@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.drop_all()


def test_health(client):
    res = client.get('/health')
    assert res.status_code == 200
    data = json.loads(res.data)
    assert data['status'] == 'ok'
    assert data['service'] == 'user-service'


def test_register_success(client):
    res = client.post('/register', json={
        'name': 'John Doe',
        'email': 'john@test.com',
        'password': 'password123'
    })
    assert res.status_code == 201
    data = json.loads(res.data)
    assert data['user']['email'] == 'john@test.com'
    assert data['user']['name'] == 'John Doe'


def test_register_missing_fields(client):
    res = client.post('/register', json={'email': 'john@test.com'})
    assert res.status_code == 400


def test_register_duplicate_email(client):
    client.post('/register', json={
        'name': 'John', 'email': 'john@test.com', 'password': 'pass123'
    })
    res = client.post('/register', json={
        'name': 'John2', 'email': 'john@test.com', 'password': 'pass456'
    })
    assert res.status_code == 409


def test_login_success(client):
    client.post('/register', json={
        'name': 'Jane', 'email': 'jane@test.com', 'password': 'secret123'
    })
    res = client.post('/login', json={
        'email': 'jane@test.com', 'password': 'secret123'
    })
    assert res.status_code == 200
    data = json.loads(res.data)
    assert 'token' in data


def test_login_wrong_password(client):
    client.post('/register', json={
        'name': 'Jane', 'email': 'jane@test.com', 'password': 'secret123'
    })
    res = client.post('/login', json={
        'email': 'jane@test.com', 'password': 'wrongpassword'
    })
    assert res.status_code == 401


def test_list_users(client):
    client.post('/register', json={
        'name': 'User1', 'email': 'u1@test.com', 'password': 'pass'
    })
    res = client.get('/users')
    assert res.status_code == 200
    data = json.loads(res.data)
    assert data['total'] == 1
