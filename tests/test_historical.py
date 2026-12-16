import json, sqlite3, tempfile, os, unittest
from pathlib import Path
from unittest.mock import patch
from app.historical import summary, load_database_pairs
from app.main import app
from app.auth import hash_password
from app.storage import db
from fastapi.testclient import TestClient

class HistoricalTest(unittest.TestCase):
    def test_summary_pairs_and_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'history.sqlite3'
            with sqlite3.connect(p) as c:
                c.executescript('CREATE TABLE controles(paciente INTEGER, mes TEXT, pas INTEGER, pad INTEGER, edad INTEGER, sexo TEXT); CREATE TABLE conflictos(paciente INTEGER,mes TEXT); CREATE TABLE auditoria(id INTEGER,payload TEXT);')
                c.execute('INSERT INTO auditoria VALUES(1,?)',(json.dumps({'hojas':{},'advertencias':[],'fuentes':{},'conteos':{}}),))
                c.executemany('INSERT INTO controles VALUES(?,?,?,?,?,?)',[(1,'2024-10-01',120,80,60,'F'),(1,'2025-01-01',130,80,60,'F'),(1,'2025-02-01',145,95,60,'F')])
            self.assertEqual(summary(p)['controles_validos'],3)
            self.assertEqual(len(load_database_pairs(p)[0]),1)
            self.assertEqual(len(load_database_pairs(p,True)[0]),2)
            with patch.dict(os.environ,{'HTA_HISTORICAL_DB':str(p),'HTA_DB_PATH':d+'/accounts.sqlite3','HTA_MODEL_PATH':d+'/none.joblib'}),TestClient(app) as client:
                with db() as c:
                    for u,r in [('admin','admin'),('doctor','medico'),('patient','usuario')]:c.execute('INSERT INTO users(username,password_hash,role) VALUES(?,?,?)',(u,hash_password('test-password-123'),r))
                self.assertEqual(client.get('/api/historico').status_code,401)
                for u,status in [('admin',200),('doctor',200),('patient',403)]:
                    t=client.post('/api/auth/login',json={'username':u,'password':'test-password-123'}).json()['access_token'];r=client.get('/api/historico',headers={'Authorization':'Bearer '+t});self.assertEqual(r.status_code,status)
                    if status==200:self.assertEqual(r.json()['por_mes'][0],{'mes':'2024-10','n':1})
