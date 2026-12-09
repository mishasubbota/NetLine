"""Unit: перевіряємо окремі моделі та функції без HTTP і SQLite."""
import pytest
from pydantic import ValidationError
from fastapi import HTTPException
from app import Category, Tariff, Login, Register, admin_only, MAX_ID
from db import passwords

# Arrange: вхідні дані; Act: виклик; Assert: перевірка.
def test_category_trim():
    assert Category(name='  Тест  ').name == 'Тест'


def test_category_short():
    with pytest.raises(ValidationError):
        Category(name='X')


def test_email_normalization():
    assert Login(email=' QA@Example.COM ', password='pass').email == 'qa@example.com'


def test_invalid_email():
    with pytest.raises(ValidationError):
        Login(email='wrong-email', password='pass')


@pytest.mark.parametrize('password', ['1234567', 'abcdefgh'])
def test_password_rule(password):
    with pytest.raises(ValidationError):
        Register(name='Student', email='qa@example.com', password=password, tariff_id=1)


@pytest.mark.parametrize('price', [0, 100001, '100'])
def test_tariff_invalid_price(price):
    with pytest.raises(ValidationError):
        Tariff(category_id=1, name='Test', speed=100, price=price, description='Test tariff')


def test_tariff_boundary():
    tariff = Tariff(category_id=1, name='Test', speed=10000, price=1, description='Test tariff')
    assert tariff.speed == 10000 and tariff.price == 1


def test_admin_only():
    with pytest.raises(HTTPException) as error:
        admin_only({'role': 'user'})
    assert error.value.status_code == 403
    assert admin_only({'role': 'admin'})['role'] == 'admin'


def test_password_hash():
    hashed = passwords.hash('TestPass123')
    assert hashed != 'TestPass123'
    assert hashed.startswith('$argon2id$')
    assert passwords.verify(hashed, 'TestPass123')


def test_register_overflow_id():
    # Регресія BUG-01: число поза діапазоном SQLite не потрапляє в SQL.
    with pytest.raises(ValidationError):
        Register(name='Student', email='qa@example.com', password='TestPass123', tariff_id=MAX_ID+1)
