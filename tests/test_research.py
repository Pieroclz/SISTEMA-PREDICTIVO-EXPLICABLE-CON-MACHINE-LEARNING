import os, tempfile, unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.auth import hash_password
from app.storage import db

class ResearchTest(unittest.TestCase):
    def test_research_storage(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'HTA_DB_PATH':d+'/test.sqlite3','HTA_API_KEY':'test-local-key-123456'}), TestClient(app) as c:
            with db() as conn: conn.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,'admin')",('admin',hash_password('test-password-123')))
            h={'Authorization':'Bearer '+c.post('/api/auth/login',json={'username':'admin','password':'test-password-123'}).json()['access_token']}
            self.assertEqual(c.get('/').status_code,200)
            self.assertEqual(c.get('/static/app.js').status_code,200)
            self.assertEqual(c.get('/api/cases').status_code,401)
            payload={'control':{'mes':'2025-08-01','sistolica':150,'diastolica':95,'historial':[]}}
            result=c.post('/api/cases',json=payload,headers=h);self.assertEqual(result.status_code,201)
            i=result.json()['id']; self.assertEqual(len(c.get('/api/cases',headers=h).json()),1)
            self.assertEqual(c.delete(f'/api/cases/{i}',headers=h).status_code,200)
            self.assertEqual(c.get('/api/cases',headers=h).json(),[])
            a={'participant':'P001','case_code':'A01','phase':'pre','truth':1,'decision':0,'seconds':60}
            self.assertEqual(c.post('/api/assessments',headers=h,json=a).status_code,201)
            self.assertEqual(c.post('/api/assessments',headers=h,json=a).status_code,409)
            self.assertEqual(c.post('/api/assessments',headers=h,json={**a,'phase':'post','case_code':'B01','decision':1,'seconds':30}).status_code,201)
            s=c.post('/api/sus',headers=h,json={'participant':'P001','answers':[5,1]*5});self.assertEqual(s.json()['score'],100)
            r=c.get('/api/research',headers=h).json();self.assertEqual(r['pre']['sensibilidad'],0);self.assertEqual(r['post']['sensibilidad'],1);self.assertEqual(r['post']['minutos'],.5);self.assertEqual(r['participantes_con_ambas_fases'],1)
