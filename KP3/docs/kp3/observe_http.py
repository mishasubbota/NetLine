import os,tempfile,json
from pathlib import Path
from fastapi.testclient import TestClient
import app,db
with tempfile.TemporaryDirectory() as d:
 db.DB=Path(d)/'manual.db'; os.environ['NETLINE_ADMIN_PASSWORD']='TestAdmin123'
 with TestClient(app.app) as c:
  r=[]
  def obs(label,response,detail=None):
   r.append({'check':label,'status_code':response.status_code,'actual':detail if detail is not None else response.json()})
  x=c.get('/api/tariffs'); obs('TC-01 API',x,len(x.json()))
  obs('TC-02 API',c.get('/api/tariffs/1'))
  data={'name':'Student QA','email':'invalid','password':'abcdefgh','tariff_id':1}; obs('TC-03 API',c.post('/api/register',json=data))
  data.update(email='manual@netline.example',password='TestPass123'); obs('TC-04 API',c.post('/api/register',json=data))
  obs('TC-05 API',c.post('/api/login',json={'email':data['email'],'password':'wrong'}))
  t=c.post('/api/login',json={'email':data['email'],'password':data['password']}); obs('TC-06 login',t,{'token_present':bool(t.json().get('access_token'))}); obs('TC-06 profile',c.get('/api/me',headers={'Authorization':'Bearer '+t.json()['access_token']}))
  obs('TC-07 API',c.get('/api/tariffs/999'))
  t=c.post('/api/login',json={'email':'admin@netline.example','password':'TestAdmin123'}); h={'Authorization':'Bearer '+t.json()['access_token']}; x=c.post('/api/categories',json={'name':'Manual QA'},headers=h); obs('TC-08 POST',x); path='/api/categories/'+str(x.json()['id']); obs('TC-08 GET',c.get(path)); obs('TC-08 PUT',c.put(path,json={'name':'Manual QA updated'},headers=h)); obs('TC-08 DELETE',c.delete(path,headers=h)); obs('TC-08 GET after DELETE',c.get(path)); obs('BUG-01 after',c.get('/api/tariffs/9223372036854775808'))
  Path('docs/kp3/evidence/http_observations.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
