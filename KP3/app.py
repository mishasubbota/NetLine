"""КП №3: REST API та статичний клієнт NetLine."""
import os
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
import jwt
from argon2.exceptions import VerificationError
from fastapi import FastAPI, Depends, HTTPException, Request, Path as ApiPath
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator
from db import connection, init_db, passwords

SECRET = os.getenv('NETLINE_SECRET') or secrets.token_urlsafe(48)

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app = FastAPI(title='NetLine REST API', lifespan=lifespan)
bearer = HTTPBearer(auto_error=False)
# SQLite INTEGER має максимум 2**63 - 1; відхиляємо надмірні ID до SQL.
MAX_ID = 2**63 - 1
ItemId = Annotated[int, ApiPath(gt=0, le=MAX_ID)]

@app.exception_handler(RequestValidationError)
async def invalid_data(request: Request, exc: RequestValidationError):
    errors = [{ 'field': '.'.join(map(str,e['loc'])), 'message': e['msg']} for e in exc.errors()]
    return JSONResponse(status_code=400, content={'detail':'Некоректні вхідні дані', 'errors':errors})

@app.exception_handler(sqlite3.IntegrityError)
async def integrity_error(request: Request, exc: sqlite3.IntegrityError):
    return JSONResponse(status_code=409, content={'detail':'Конфлікт даних: дублювання або пов’язаний запис.'})

class Category(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    name: str = Field(min_length=2, max_length=60)

class Tariff(Category):
    category_id: int = Field(gt=0, le=MAX_ID, strict=True)
    speed: int = Field(ge=1, le=10000, strict=True)
    price: int = Field(ge=1, le=100000, strict=True)
    description: str = Field(min_length=3, max_length=500)

class Login(BaseModel):
    email: str = Field(max_length=100)
    password: str = Field(min_length=1, max_length=64)
    @field_validator('email')
    @classmethod
    def email_format(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
            raise ValueError('Некоректна електронна пошта')
        return value

class Register(Login):
    name: str = Field(min_length=3, max_length=40)
    tariff_id: int = Field(gt=0, le=MAX_ID, strict=True)
    @field_validator('name')
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if len(value) < 3:
            raise ValueError('Ім’я має містити щонайменше 3 символи')
        return value
    @field_validator('password')
    @classmethod
    def password_rule(cls, value):
        if len(value) < 8 or not re.search(r'[0-9]', value):
            raise ValueError('Пароль: від 8 символів і хоча б одна цифра')
        return value

def get_row(db, sql, args=()):
    row = db.execute(sql, args).fetchone()
    if row is None:
        raise HTTPException(404, 'Запис не знайдено')
    return dict(row)

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise HTTPException(401, 'Потрібно увійти', headers={'WWW-Authenticate':'Bearer'})
    try:
        claims = jwt.decode(credentials.credentials, SECRET, algorithms=['HS256'], options={'require':['exp','sub']})
        user_id = int(claims['sub'])
    except (jwt.PyJWTError, ValueError, TypeError):
        raise HTTPException(401, 'Недійсний або прострочений токен')
    with connection() as db:
        row = db.execute('SELECT id,name,email,tariff_id,role FROM users WHERE id=?',(user_id,)).fetchone()
        if row is None:
            raise HTTPException(401, 'Користувача не знайдено')
        return dict(row)

def admin_only(user=Depends(current_user)):
    if user['role'] != 'admin':
        raise HTTPException(403, 'Потрібні права адміністратора')
    return user

@app.post('/api/register', status_code=201)
def register(data: Register):
    with connection() as db:
        get_row(db,'SELECT id FROM tariffs WHERE id=?',(data.tariff_id,))
        cur = db.execute('INSERT INTO users(name,email,password_hash,tariff_id) VALUES (?,?,?,?)',
                         (data.name,data.email,passwords.hash(data.password),data.tariff_id))
        return {'id':cur.lastrowid,'name':data.name,'email':data.email,'tariff_id':data.tariff_id}

@app.post('/api/login')
def login(data: Login):
    with connection() as db:
        row = db.execute('SELECT * FROM users WHERE email=?',(data.email,)).fetchone()
        try:
            if row is None or not passwords.verify(row['password_hash'],data.password):
                raise HTTPException(401,'Неправильна пошта або пароль')
        except VerificationError:
            raise HTTPException(401,'Неправильна пошта або пароль')
        token = jwt.encode({'sub':str(row['id']),'exp':datetime.now(timezone.utc)+timedelta(hours=1)},SECRET,algorithm='HS256')
        return {'access_token':token,'token_type':'bearer','name':row['name']}

@app.get('/api/me')
def me(user=Depends(current_user)):
    return user

@app.get('/api/categories')
def categories():
    with connection() as db:
        return [dict(r) for r in db.execute('SELECT * FROM categories ORDER BY id')]

@app.get('/api/categories/{item_id}')
def category(item_id: ItemId):
    with connection() as db:
        return get_row(db,'SELECT * FROM categories WHERE id=?',(item_id,))

@app.post('/api/categories', status_code=201)
def create_category(data: Category, admin=Depends(admin_only)):
    with connection() as db:
        cur = db.execute('INSERT INTO categories(name) VALUES (?)',(data.name,))
        return {'id':cur.lastrowid,'name':data.name}

@app.put('/api/categories/{item_id}')
def update_category(item_id: ItemId, data: Category, admin=Depends(admin_only)):
    with connection() as db:
        get_row(db,'SELECT id FROM categories WHERE id=?',(item_id,))
        db.execute('UPDATE categories SET name=? WHERE id=?',(data.name,item_id))
        return {'id':item_id,'name':data.name}

@app.delete('/api/categories/{item_id}')
def delete_category(item_id: ItemId, admin=Depends(admin_only)):
    with connection() as db:
        if not db.execute('DELETE FROM categories WHERE id=?',(item_id,)).rowcount:
            raise HTTPException(404,'Категорію не знайдено')
        return {'deleted':item_id}

TARIFF_SQL = 'SELECT tariffs.*, categories.name AS category FROM tariffs JOIN categories ON categories.id=tariffs.category_id'

@app.get('/api/tariffs')
def tariffs():
    with connection() as db:
        return [dict(r) for r in db.execute(TARIFF_SQL+' ORDER BY tariffs.id')]

@app.get('/api/tariffs/{item_id}')
def tariff(item_id: ItemId):
    with connection() as db:
        return get_row(db,TARIFF_SQL+' WHERE tariffs.id=?',(item_id,))

@app.post('/api/tariffs', status_code=201)
def create_tariff(data: Tariff, admin=Depends(admin_only)):
    with connection() as db:
        get_row(db,'SELECT id FROM categories WHERE id=?',(data.category_id,))
        cur = db.execute('INSERT INTO tariffs(category_id,name,speed,price,description) VALUES (?,?,?,?,?)',
                         (data.category_id,data.name,data.speed,data.price,data.description))
        return get_row(db,TARIFF_SQL+' WHERE tariffs.id=?',(cur.lastrowid,))

@app.put('/api/tariffs/{item_id}')
def update_tariff(item_id: ItemId, data: Tariff, admin=Depends(admin_only)):
    with connection() as db:
        get_row(db,'SELECT id FROM tariffs WHERE id=?',(item_id,))
        get_row(db,'SELECT id FROM categories WHERE id=?',(data.category_id,))
        db.execute('UPDATE tariffs SET category_id=?,name=?,speed=?,price=?,description=? WHERE id=?',
                   (data.category_id,data.name,data.speed,data.price,data.description,item_id))
        return get_row(db,TARIFF_SQL+' WHERE tariffs.id=?',(item_id,))

@app.delete('/api/tariffs/{item_id}')
def delete_tariff(item_id: ItemId, admin=Depends(admin_only)):
    with connection() as db:
        if not db.execute('DELETE FROM tariffs WHERE id=?',(item_id,)).rowcount:
            raise HTTPException(404,'Тариф не знайдено')
        return {'deleted':item_id}

# Підключаємо клієнт після API, щоб маршрути /api не перекривалися.
app.mount('/',StaticFiles(directory=Path(__file__).resolve().parent/'site',html=True),name='site')
