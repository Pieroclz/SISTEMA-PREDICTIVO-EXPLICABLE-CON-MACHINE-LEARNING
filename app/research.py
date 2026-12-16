"""Registro local de casos anónimos y evaluaciones de investigación."""
import json, os, sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timezone
router=APIRouter(tags=['Investigación'])

from .storage import db
from .statistics import human_statistics
from .auth import require, current_user
from fastapi import Depends

class CaseInput(BaseModel):
    # Reusar la validación de Control desde el endpoint, evitando importación circular.
    control: dict
class Assessment(BaseModel):
    participant: str=Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,19}$')
    case_code: str=Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,19}$')
    phase: Literal['pre','post']
    truth: Literal[0,1]
    decision: Literal[0,1]
    seconds: float=Field(gt=0,le=86400)
class SUS(BaseModel):
    participant: str=Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,19}$')
    answers: list[Literal[1,2,3,4,5]]=Field(min_length=10,max_length=10)

@router.get('/cases')
def cases(u=Depends(current_user)):
    with db() as c:
        query='SELECT * FROM cases'; args=()
        if u['role']=='medico': query+=' WHERE medico_id=?'; args=(u['id'],)
        if u['role']=='usuario': query+=' WHERE usuario_id=?'; args=(u['id'],)
        return [{'id':r['id'],'control':json.loads(r['payload']),'created':r['created'], **({'medico_id':r['medico_id'],'usuario_id':r['usuario_id']} if u['role']=='admin' else {})} for r in c.execute(query+' ORDER BY id DESC',args)]
@router.post('/cases',status_code=201)
def save_case(body:CaseInput,u=Depends(require('admin','medico'))):
    from .main import Control
    from pydantic import ValidationError
    try: control=Control.model_validate(body.control).model_dump(mode='json')
    except ValidationError: raise HTTPException(422,'Control o historial inválido.')
    with db() as c:
        cur=c.execute('INSERT INTO cases(payload,created,medico_id) VALUES(?,?,?)',(json.dumps(control),datetime.now(timezone.utc).isoformat(),u['id'] if u['role']=='medico' else None))
        return {'id':cur.lastrowid}
class Assignment(BaseModel):
    medico_id: int | None=None
    usuario_id: int | None=None
@router.patch('/cases/{case_id}/assignment')
def assign_case(case_id:int,body:Assignment,u=Depends(require('admin'))):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        for uid,role in [(body.medico_id,'medico'),(body.usuario_id,'usuario')]:
            if uid is not None and not c.execute('SELECT 1 FROM users WHERE id=? AND role=? AND active=1',(uid,role)).fetchone(): raise HTTPException(422,'La cuenta asignada debe estar activa y tener el rol correcto.')
        if c.execute('UPDATE cases SET medico_id=?,usuario_id=? WHERE id=?',(body.medico_id,body.usuario_id,case_id)).rowcount==0: raise HTTPException(404,'Caso no encontrado.')
    return {'ok':True}
@router.delete('/cases/{case_id}')
def delete_case(case_id:int,u=Depends(require('admin'))):
    with db() as c:
        if c.execute('DELETE FROM cases WHERE id=?',(case_id,)).rowcount==0: raise HTTPException(404,'Caso no encontrado.')
    return {'deleted':True}
@router.post('/assessments',status_code=201)
def assessment(a:Assessment,u=Depends(require('admin'))):
    with db() as c:
        try: c.execute('INSERT INTO assessments(participant,case_code,phase,truth,decision,seconds) VALUES(?,?,?,?,?,?)',(a.participant,a.case_code,a.phase,a.truth,a.decision,a.seconds))
        except sqlite3.IntegrityError: raise HTTPException(409,'Ya existe esta evaluación para el código, caso y fase.')
    return {'saved':True}
@router.post('/sus',status_code=201)
def sus(a:SUS,u=Depends(require('admin'))):
    score=2.5*sum(v-1 if i%2==0 else 5-v for i,v in enumerate(a.answers))
    with db() as c:
        try: c.execute('INSERT INTO sus VALUES(?,?,?)',(a.participant,json.dumps(a.answers),score))
        except sqlite3.IntegrityError: raise HTTPException(409,'Ya existe un cuestionario para este código.')
    return {'score':score}
@router.get('/research')
def research(u=Depends(require('admin'))):
    with db() as c:
        rows=[dict(r) for r in c.execute('SELECT * FROM assessments ORDER BY id')]; susrows=[dict(r) for r in c.execute('SELECT * FROM sus')]
    def summarize(rr):
        tp=sum(r['truth']==1 and r['decision']==1 for r in rr); pos=sum(r['truth']==1 for r in rr); pred=sum(r['decision']==1 for r in rr)
        return {'n':len(rr),'sensibilidad':tp/pos if pos else None,'vpp':tp/pred if pred else None,'minutos':sum(r['seconds'] for r in rr)/len(rr)/60 if rr else None}
    pre={r['participant'] for r in rows if r['phase']=='pre'}; post={r['participant'] for r in rows if r['phase']=='post'}
    paired=sorted(pre&post)
    return {'pre':summarize([r for r in rows if r['phase']=='pre']),'post':summarize([r for r in rows if r['phase']=='post']),
      'participantes_con_ambas_fases':len(paired),'sus':{'n':len(susrows),'media':sum(r['score'] for r in susrows)/len(susrows) if susrows else None},
      'pruebas_exploratorias':human_statistics(rows,susrows),
      'registros':rows,'respuestas_sus':[{'participant':r['participant'],'answers':json.loads(r['answers']),'score':r['score']} for r in susrows],
      'aviso':'Resúmenes descriptivos y Wilcoxon exploratorio por profesional; validar juegos A/B, completar protocolo y verificar supuestos antes de inferencia definitiva. Los p no están ajustados por multiplicidad.'}
