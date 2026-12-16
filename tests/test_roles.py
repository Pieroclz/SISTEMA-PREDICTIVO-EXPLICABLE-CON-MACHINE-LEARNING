import os,tempfile,unittest,sqlite3
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.storage import db
from app.auth import hash_password,_attempts

class RolesTest(unittest.TestCase):
 def test_permissions(self):
    with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'HTA_DB_PATH':d+'/test.sqlite3','HTA_API_KEY':'old-key-not-valid'}),TestClient(app) as c:
      _attempts.clear()
      with db() as conn: conn.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,'admin')",('admin',hash_password('test-password-123')))
      def login(n,p='test-password-123'):
        r=c.post('/api/auth/login',json={'username':n,'password':p}); self.assertEqual(r.status_code,200,r.text);return {'Authorization':'Bearer '+r.json()['access_token']}
      self.assertEqual(c.get('/api/cases',headers={'X-API-Key':'old-key-not-valid'}).status_code,401)
      self.assertEqual(c.post('/api/auth/login',json={'username':'admin','password':'bad'}).status_code,401)
      a=login('admin');ids={}
      for n,role in [('doctor1','medico'),('doctor2','medico'),('user1','usuario'),('user2','usuario')]:
        r=c.post('/api/admin/users',headers=a,json={'username':n,'password':'test-password-123','role':role});self.assertEqual(r.status_code,201,r.text);ids[n]=r.json()['id']; self.assertNotIn('password_hash',r.json())
      m=login('doctor1'); m2=login('doctor2'); u=login('user1'); u2=login('user2')
      for h in [m,m2,u,u2]: self.assertEqual(c.get('/api/admin/users',headers=h).status_code,403)
      payload={'control':{'mes':'2025-08-01','sistolica':150,'diastolica':95,'historial':[]}}
      self.assertEqual(c.post('/api/cases',headers=u,json=payload).status_code,403)
      self.assertEqual(c.get('/metrics',headers=u).status_code,403)
      self.assertEqual(c.post('/predict',headers=u,json=payload['control']).status_code,403)
      self.assertEqual(c.get('/api/research',headers=m).status_code,403)
      self.assertEqual(c.get('/api/research',headers=u).status_code,403)
      r=c.post('/api/cases',headers=m,json=payload);self.assertEqual(r.status_code,201); i=r.json()['id']
      self.assertEqual(len(c.get('/api/cases',headers=m).json()),1);self.assertEqual(c.get('/api/cases',headers=m2).json(),[]);self.assertEqual(c.get('/api/cases',headers=u).json(),[])
      self.assertEqual(c.patch(f'/api/cases/{i}/assignment',headers=m,json={'usuario_id':ids['user1']}).status_code,403)
      self.assertEqual(c.delete(f'/api/cases/{i}',headers=m).status_code,403)
      self.assertEqual(c.patch(f'/api/cases/{i}/assignment',headers=a,json={'medico_id':ids['doctor1'],'usuario_id':ids['user1']}).status_code,200)
      self.assertEqual(len(c.get('/api/cases',headers=u).json()),1);self.assertEqual(c.get('/api/cases',headers=u2).json(),[])
      self.assertEqual(c.patch('/api/admin/users/'+str(ids['user1']),headers=a,json={'active':False}).status_code,200)
      self.assertEqual(c.get('/api/cases',headers=u).status_code,401)
      self.assertEqual(c.patch('/api/admin/users/1',headers=a,json={'role':'usuario'}).status_code,400)
      self.assertEqual(c.post('/api/auth/password',headers=m,json={'current_password':'test-password-123','new_password':'new-test-password-123'}).status_code,200)
      self.assertEqual(c.get('/api/cases',headers=m).status_code,401); m=login('doctor1','new-test-password-123')
      self.assertEqual(c.post('/api/auth/logout',headers=m).status_code,200);self.assertEqual(c.get('/api/cases',headers=m).status_code,401)
      self.assertEqual(c.delete(f'/api/cases/{i}',headers=a).status_code,200)
 def test_migration(self):
    with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'HTA_DB_PATH':d+'/old.sqlite3'}):
      from contextlib import closing
      with closing(sqlite3.connect(os.environ['HTA_DB_PATH'])) as c:
        c.execute('CREATE TABLE cases(id INTEGER PRIMARY KEY,payload TEXT NOT NULL,created TEXT NOT NULL)');c.execute("INSERT INTO cases VALUES(1,'{}','old')");c.commit()
      with db() as c:
        r=c.execute('SELECT * FROM cases').fetchone();self.assertEqual(r['created'],'old');self.assertIsNone(r['medico_id']);self.assertIsNone(r['usuario_id'])
