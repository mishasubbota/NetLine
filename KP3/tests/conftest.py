"""Спільна підготовка: кожен API-тест має незалежну тимчасову SQLite БД."""
import pytest
from fastapi.testclient import TestClient
import app
import db

@pytest.fixture
def client(tmp_path, monkeypatch):
    # Підміняємо шлях до БД, а не SQL-логіку; робочий netline.db не змінюється.
    monkeypatch.setattr(db, 'DB', tmp_path / 'test.db')
    monkeypatch.setenv('NETLINE_ADMIN_PASSWORD', 'TestAdmin123')
    # Контекст запускає lifespan: init_db() створює таблиці та початкові записи.
    with TestClient(app.app) as test_client:
        yield test_client

@pytest.fixture
def admin_headers(client):
    response = client.post('/api/login', json={
        'email': 'admin@netline.example', 'password': 'TestAdmin123'})
    assert response.status_code == 200
    return {'Authorization': 'Bearer ' + response.json()['access_token']}

@pytest.fixture
def user_data():
    return {'name': 'Тестовий користувач', 'email': 'qa@netline.example',
            'password': 'TestPass123', 'tariff_id': 1}
