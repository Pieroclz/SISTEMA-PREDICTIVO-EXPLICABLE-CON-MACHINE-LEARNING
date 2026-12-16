import os
from pathlib import Path
from contextlib import asynccontextmanager
import joblib
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from .auth import router as auth_router, require
from pydantic import BaseModel, Field, model_validator
from typing import Literal
from datetime import date
from .data import month_number
from .model import predict

@asynccontextmanager
async def lifespan(app):
    path=Path(os.environ.get('HTA_MODEL_PATH','artifacts/model.joblib'))
    # Cargar únicamente artefactos propios y de confianza: joblib usa pickle.
    app.state.artifact=joblib.load(path) if path.is_file() else None
    yield

app=FastAPI(title='API HTA – prototipo de investigación',version='6.2.0',lifespan=lifespan)
app.include_router(auth_router, prefix="/api")

@app.exception_handler(RequestValidationError)
async def validation_error(request:Request, exc:RequestValidationError):
    return JSONResponse(status_code=422,content={'detail':[{'loc':e['loc'],'msg':e['msg'],'type':e['type']} for e in exc.errors()]})

@app.middleware('http')
async def prevent_cache(request, call_next):
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    return response


def artifact():
    if app.state.artifact is None: raise HTTPException(503,'Modelo aún no entrenado. Ejecutar app.train y reiniciar.')
    if app.state.artifact.get('version')!=3: raise HTTPException(503,'Modelo anterior incompatible. Entrenar v3 y reiniciar.')
    return app.state.artifact

class Medicion(BaseModel):
    model_config={'extra':'forbid'}
    mes: date = Field(description='Mes del control, formato AAAA-MM-01; no implica día real de consulta')
    sistolica: int = Field(ge=60,le=260)
    diastolica: int = Field(ge=30,le=160)
    @model_validator(mode='after')
    def validate_bp(self):
        if self.sistolica<=self.diastolica: raise ValueError('La PAS debe superar la PAD.')
        if self.mes.day!=1: raise ValueError('Usar el primer día del mes como referencia mensual.')
        return self

class Control(Medicion):
    edad: int | None = Field(default=None,ge=18,le=120)
    sexo: Literal['F','M'] | None = None
    historial: list[Medicion] = Field(default_factory=list,max_length=120,description='Controles anteriores al actual, uno por mes.')
    model_config={'extra':'forbid','json_schema_extra':{'example':{
        'mes':'2025-08-01','sistolica':150,'diastolica':95,'edad':65,'sexo':'F',
        'historial':[{'mes':'2025-06-01','sistolica':135,'diastolica':85},
                     {'mes':'2025-07-01','sistolica':140,'diastolica':90}]}}}
    @model_validator(mode='after')
    def validate_history(self):
        months=[month_number(h.mes) for h in self.historial]
        if len(set(months))!=len(months) or any(m>=month_number(self.mes) for m in months):
            raise ValueError('El historial debe tener meses únicos anteriores al control actual.')
        return self

@app.get('/health')
def health(): return {'estado':'ok','modelo_cargado':app.state.artifact is not None and app.state.artifact.get('version')==3,'uso':'solo investigación'}

@app.get('/metrics',dependencies=[Depends(require('admin','medico'))])
def metrics(): return artifact()['report']

@app.get('/api/historico',dependencies=[Depends(require('admin','medico'))])
def historical_summary():
    from .historical import summary, DEFAULT_DB
    path=Path(os.getenv('HTA_HISTORICAL_DB',str(DEFAULT_DB)))
    if not path.is_file(): raise HTTPException(404,'Base histórica no importada.')
    a=summary(path)
    a['por_mes']=[{'mes':r['mes'],'n':r['n']} for r in a['por_mes']]
    return a

@app.post('/predict',dependencies=[Depends(require('admin','medico'))])
def prediction(data:Control): return predict(artifact(),data.model_dump(mode='json'))

# Módulos de investigación local; no se importan datos identificables al sistema.
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .research import router as research_router
app.include_router(research_router, prefix='/api')
FRONTEND=Path(__file__).resolve().parent.parent/'frontend'
app.mount('/static', StaticFiles(directory=FRONTEND), name='static')
@app.get('/',include_in_schema=False)
def index(): return FileResponse(FRONTEND/'index.html')
