"""SQLite: схема, початкові тарифи та підключення."""
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from argon2 import PasswordHasher

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('NETLINE_DB', ROOT / 'netline.db'))
passwords = PasswordHasher()

@contextmanager
def connection():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    try:
        with db:
            yield db
    finally:
        db.close()

def init_db():
    with connection() as db:
        new = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='categories'").fetchone() is None
        db.executescript((ROOT / 'schema.sql').read_text(encoding='utf-8'))
        if new:
            db.executemany('INSERT INTO categories(id,name) VALUES (?,?)', [(1,'Базовий'),(2,'Оптимальний'),(3,'Преміум')])
            db.executemany('INSERT INTO tariffs(id,category_id,name,speed,price,description) VALUES (?,?,?,?,?,?)', [
                (1,1,'Старт',50,180,'Для пошти, навчання та перегляду сайтів.'),
                (2,1,'Домашній',100,220,'Для щоденного користування інтернетом.'),
                (3,2,'Комфорт',200,280,'Для відео, роботи та кількох пристроїв.'),
                (4,2,'Активний',300,330,'Для онлайн-ігор та потокового відео.'),
                (5,3,'Швидкий',500,400,'Для великих файлів та всієї родини.'),
                (6,3,'Гігабіт',1000,550,'Для інтенсивного користування мережею.')])
        # Демонстраційний адміністратор створюється лише за явної згоди через змінну середовища.
        admin = os.getenv('NETLINE_ADMIN_PASSWORD')
        if admin and not db.execute('SELECT 1 FROM users WHERE role=?', ('admin',)).fetchone():
            if len(admin) < 8:
                raise ValueError('NETLINE_ADMIN_PASSWORD: мінімум 8 символів')
            db.execute('INSERT INTO users(name,email,password_hash,role) VALUES (?,?,?,?)',
                       ('Адміністратор','admin@netline.example',passwords.hash(admin),'admin'))
