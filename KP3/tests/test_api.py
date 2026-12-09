"""API: TestClient надсилає HTTP-запити до реального FastAPI з тестовою БД."""
from app import MAX_ID


def test_list_tariffs(client):
    response = client.get('/api/tariffs')
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 6
    assert {'id', 'name', 'category', 'category_id', 'speed', 'price', 'description'} <= items[0].keys()
    assert items[0]['name'] == 'Старт'


def test_missing_tariff(client):
    response = client.get('/api/tariffs/999')
    assert response.status_code == 404
    assert 'detail' in response.json()


def test_registration_and_profile(client, user_data):
    response = client.post('/api/register', json=user_data)
    assert response.status_code == 201
    assert 'password_hash' not in response.json()
    login = client.post('/api/login', json={k: user_data[k] for k in ('email', 'password')})
    assert login.status_code == 200
    token = login.json()['access_token']
    profile = client.get('/api/me', headers={'Authorization': 'Bearer ' + token})
    assert profile.status_code == 200
    assert profile.json()['email'] == user_data['email']
    assert profile.json()['role'] == 'user'


def test_duplicate_email(client, user_data):
    assert client.post('/api/register', json=user_data).status_code == 201
    assert client.post('/api/register', json=user_data).status_code == 409


def test_registration_validation(client, user_data):
    user_data.pop('password')
    response = client.post('/api/register', json=user_data)
    assert response.status_code == 400
    assert any('password' in e['field'] for e in response.json()['errors'])


def test_wrong_password(client):
    response = client.post('/api/login', json={'email':'admin@netline.example','password':'wrong'})
    assert response.status_code == 401


def test_guest_cannot_create(client):
    response = client.post('/api/categories', json={'name':'Test'})
    assert response.status_code == 401


def test_user_cannot_create(client, user_data):
    assert client.post('/api/register', json=user_data).status_code == 201
    token = client.post('/api/login', json={'email':user_data['email'], 'password':user_data['password']}).json()['access_token']
    response = client.post('/api/categories', json={'name':'Test'}, headers={'Authorization':'Bearer '+token})
    assert response.status_code == 403


def test_category_crud(client, admin_headers):
    created = client.post('/api/categories', json={'name':'QA category'}, headers=admin_headers)
    assert created.status_code == 201
    path = '/api/categories/' + str(created.json()['id'])
    assert client.get(path).json()['name'] == 'QA category'
    updated = client.put(path, json={'name':'QA updated'}, headers=admin_headers)
    assert updated.status_code == 200
    assert client.get(path).json()['name'] == 'QA updated'
    assert client.delete(path, headers=admin_headers).status_code == 200
    assert client.get(path).status_code == 404


def test_tariff_crud(client, admin_headers):
    data = {'category_id':1,'name':'QA tariff','speed':100,'price':200,'description':'Test tariff'}
    created = client.post('/api/tariffs', json=data, headers=admin_headers)
    assert created.status_code == 201
    path = '/api/tariffs/' + str(created.json()['id'])
    assert client.get(path).json()['price'] == 200
    data['price'] = 250
    assert client.put(path, json=data, headers=admin_headers).status_code == 200
    assert client.get(path).json()['price'] == 250
    assert client.delete(path, headers=admin_headers).status_code == 200
    assert client.get(path).status_code == 404


def test_foreign_key_restrict(client, admin_headers):
    # Категорію, що має тарифи, не можна видалити.
    assert client.delete('/api/categories/1', headers=admin_headers).status_code == 409


def test_overflow_id_regression(client):
    response = client.get(f'/api/tariffs/{MAX_ID+1}')
    assert response.status_code == 400
    assert 'errors' in response.json()


def test_overflow_body_regression(client, user_data):
    user_data['tariff_id'] = MAX_ID + 1
    assert client.post('/api/register', json=user_data).status_code == 400
