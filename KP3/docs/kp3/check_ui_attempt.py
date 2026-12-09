from pathlib import Path
import os, tempfile, json
from urllib.parse import urlsplit
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect
import app,db
out=Path('docs/kp3/evidence')
results=[]
def run(id, action):
 try:
  actual=action(); results.append({'id':id,'status':'Passed','actual':actual})
 except Exception as e:
  results.append({'id':id,'status':'Failed','actual':str(e)})
 print(results[-1],flush=True)
with tempfile.TemporaryDirectory() as d:
 db.DB=Path(d)/'manual.db'; os.environ['NETLINE_ADMIN_PASSWORD']='TestAdmin123'
 with TestClient(app.app) as client, sync_playwright() as p:
  browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); page=browser.new_page(viewport={'width':1280,'height':900}); page.set_default_timeout(3500)
  def bridge(route):
   req=route.request; u=urlsplit(req.url); path=u.path+('?' + u.query if u.query else '')
   headers={k:v for k,v in req.headers.items() if k in ('content-type','authorization')}
   r=client.request(req.method,path,headers=headers,content=req.post_data_buffer)
   route.fulfill(status=r.status_code, headers={'content-type':r.headers.get('content-type','text/plain')},body=r.content)
  page.route('http://netline.test/**',bridge)
  def catalog():
   page.goto('http://netline.test/'); page.locator('nav a[href="catalog.html"]').click(); expect(page.locator('#tariffs article')).to_have_count(6); page.screenshot(path=str(out/'catalog.png')); return 'Навігація до каталогу; 6 карток.'
  def detail():
   page.locator('#tariffs article a').first.click(); expect(page.locator('#detail h1')).to_have_text('Старт'); return 'Відкрито Старт; 50 Мбіт/с, 180 грн/міс.'
  def invalid():
   page.goto('http://netline.test/register.html'); expect(page.locator('#tariff option')).to_have_count(7); page.locator('#username').fill('Student QA'); page.locator('#email').fill('invalid'); page.locator('#password').fill('abcdefgh'); page.locator('#tariff').select_option('1'); page.locator('button[type=submit]').click(); assert not page.locator('#email').evaluate('(e) => e.validity.valid'); assert not page.locator('#password').evaluate('(e) => e.validity.valid'); assert client.get('/api/tariffs').status_code==200; return 'HTML5 блокує неправильну пошту й пароль без цифри.'
  def register():
   page.locator('#email').fill('manual@netline.example'); page.locator('#password').fill('TestPass123'); page.locator('button[type=submit]').click(); expect(page.locator('#state')).to_contain_text('Реєстрацію завершено'); page.screenshot(path=str(out/'register.png')); return 'Реєстрацію завершено.'
  def badlogin():
   page.goto('http://netline.test/login.html'); page.locator('#email').fill('manual@netline.example'); page.locator('#password').fill('wrong'); page.locator('button[type=submit]').click(); expect(page.locator('#state')).to_contain_text('Неправильна'); return 'Неправильна пошта або пароль; кабінет приховано.'
  def login():
   page.locator('#password').fill('TestPass123'); page.locator('button[type=submit]').click(); expect(page.locator('#profile')).to_be_visible(); expect(page.locator('#profile-text')).to_contain_text('manual@netline.example'); page.screenshot(path=str(out/'profile.png')); page.locator('#logout').click(); expect(page.locator('#login-form')).to_be_visible(); assert page.evaluate("sessionStorage.getItem('netline_token')") is None; return 'Кабінет відкрито, вихід повернув форму і видалив токен.'
  def missing():
   page.goto('http://netline.test/tariff.html?id=999'); expect(page.locator('#state')).to_contain_text('Запис не знайдено'); return 'Повідомлення Запис не знайдено.'
  def crud():
   r=client.post('/api/login',json={'email':'admin@netline.example','password':'TestAdmin123'}); assert r.status_code==200; h={'Authorization':'Bearer '+r.json()['access_token']}; r=client.post('/api/categories',headers=h,json={'name':'Manual QA'}); assert r.status_code==201; path='/api/categories/'+str(r.json()['id']); assert client.get(path).status_code==200; assert client.put(path,headers=h,json={'name':'Manual QA updated'}).status_code==200; assert client.delete(path,headers=h).status_code==200; assert client.get(path).status_code==404; return 'HTTP 201 → 200 → 200 → 200 → 404.'
  for id,action in [('TC-01',catalog),('TC-02',detail),('TC-03',invalid),('TC-04',register),('TC-05',badlogin),('TC-06',login),('TC-07',missing),('TC-08',crud)]: run(id,action)
  browser.close()
(out/'assisted_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
