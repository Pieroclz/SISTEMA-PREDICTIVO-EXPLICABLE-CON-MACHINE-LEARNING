import unittest, os, tempfile, json
from pathlib import Path
from unittest.mock import patch
import joblib
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.auth import hash_password
from app.storage import db
from app.data import FEATURES,vector
from app.model import explain
from app.train import make_model,fit_calibrator

class TestV3(unittest.TestCase):
    def setUp(self):
        self.row={'mes':'2025-08-01','sistolica':150,'diastolica':95,'edad':65,'sexo':'F',
                  'historial':[{'mes':'2025-06-01','sistolica':135,'diastolica':85},{'mes':'2025-07-01','sistolica':140,'diastolica':90}]}
    def test_features(self):
        x=dict(zip(FEATURES,vector(self.row,60)))
        self.assertAlmostEqual(x['media_sistolica_3'],425/3)
        self.assertEqual(x['controles_previos'],2)
        self.assertEqual(x['fraccion_previos_no_controlados'],0.5)
        self.assertEqual(x['meses_desde_previo'],1)
        self.assertEqual(x['presion_pulso'],55)
        self.assertAlmostEqual(x['tendencia_sistolica_3_por_mes'],7.5)
    def test_api_and_explanation(self):
        rng=np.random.default_rng(42); X=rng.normal(size=(80,len(FEATURES))); y=np.array([0,1]*40)
        for name in ('regresion_logistica','random_forest_balanceado','xgboost'):
            pipe=make_model(name,y).fit(X,y)
            method,scale,base,con=explain(pipe,X[:1]); p=pipe.predict_proba(X[:1])[0,1]
            expected=np.log(p/(1-p)) if scale=='logit_original' else p
            self.assertAlmostEqual(base+con.sum(),expected,places=4)
        pipe=make_model('random_forest_balanceado',y).fit(X,y)
        cal=fit_calibrator(y,np.linspace(.1,.9,len(y)))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'model.joblib'
            joblib.dump({'version':3,'features':FEATURES,'pipeline':pipe,'calibrator':cal,'median_age':60.,'threshold':.25,'algorithm':'random_forest_balanceado','report':{}},path)
            with patch.dict(os.environ,{'HTA_MODEL_PATH':str(path),'HTA_DB_PATH':d+'/test.sqlite3'}):
                with TestClient(app) as c:
                    with db() as conn: conn.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,'admin')",('admin',hash_password('test-password-123')))
                    h={'Authorization':'Bearer '+c.post('/api/auth/login',json={'username':'admin','password':'test-password-123'}).json()['access_token']}
                    self.assertTrue(c.get('/health').json()['modelo_cargado'])
                    self.assertEqual(c.get('/metrics').status_code,401)
                    self.assertEqual(c.get('/metrics',headers=h).status_code,200)
                    response=c.post('/predict',json=self.row,headers=h)
                    self.assertEqual(response.status_code,200)
                    self.assertEqual(len(response.json()['explicacion']),20)
                    self.assertEqual(c.post('/predict',json={**self.row,'historial':[]},headers=h).status_code,200)
                    self.assertEqual(c.post('/predict',json={**self.row,'historial':[{'mes':self.row['mes'],'sistolica':135,'diastolica':85}]},headers=h).status_code,422)
                    self.assertEqual(c.get('/openapi.json').status_code,200)
if __name__=='__main__': unittest.main()
