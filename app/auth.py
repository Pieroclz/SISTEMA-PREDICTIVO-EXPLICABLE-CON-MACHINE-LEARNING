"""Autenticación local: contraseñas scrypt, sesiones opacas revocables, RBAC."""
import hashlib, hmac, secrets, time, getpass, re, sys, threading
from collections import deque
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from .storage import db

router=APIRouter(tags=['Autenticación y cuentas'])
Role=Literal['admin','medico','usuario']
USERNAME=r'^[a-zA-Z][a-zA-Z0-9_.-]{2,31}$'
TTL=8*3600
bearer=HTTPBearer(auto_error=False)

def hash_password(password, salt=None):
    salt=secrets.token_hex(16) if salt is None else salt
    return salt+':'+hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=32768,r=8,p=1,dklen=32,maxmem=64*1024*1024).hex()

def verify_password(password, stored):
    try: return hmac.compare_digest(hash_password(password,stored.split(':')[0]),stored)
    except (ValueError,TypeError): return False

DUMMY=hash_password(secrets.token_urlsafe(24))
def digest(token): return hashlib.sha256(token.encode()).hexdigest()
def public(u): return {k:u[k] for k in ('id','username','role','active')}
def current_user(cred: HTTPAuthorizationCredentials | None=Depends(bearer)):
    if not cred or cred.scheme.lower()!='bearer' or len(cred.credentials)>256: raise HTTPException(401,'Inicia sesión.',headers={'WWW-Authenticate':'Bearer'})
    with db() as c:
        u=c.execute('SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token_hash=? AND s.expires>? AND u.active=1',(digest(cred.credentials),int(time.time()))).fetchone()
    if not u: raise HTTPException(401,'Sesión inválida o vencida.',headers={'WWW-Authenticate':'Bearer'})
    return public(u)

def require(*roles):
    def check(u=Depends(current_user)):
        if u['role'] not in roles: raise HTTPException(403,'Tu rol no tiene permiso para esta operación.')
        return u
    return check

class Login(BaseModel):
    username: str=Field(min_length=1,max_length=32)
    password: str=Field(min_length=1,max_length=128)
class NewUser(BaseModel):
    username: str=Field(pattern=USERNAME)
    password: str=Field(min_length=12,max_length=128)
    role: Role
class UpdateUser(BaseModel):
    role: Role | None=None
    active: bool | None=None
    password: str | None=Field(default=None,min_length=12,max_length=128)
class PasswordChange(BaseModel):
    current_password: str=Field(min_length=1,max_length=128)
    new_password: str=Field(min_length=12,max_length=128)

# Limitación local por IP en un solo proceso; no sustituye un proxy de producción.
_attempts={}; _lock=threading.Lock()
def throttle(request):
    ip=request.client.host if request.client else 'local'
    now=time.monotonic()
    with _lock:
        for k in list(_attempts):
            if not _attempts[k] or now-_attempts[k][-1]>60: del _attempts[k]
        q=_attempts.setdefault(ip,deque())
        while q and now-q[0]>60: q.popleft()
        if len(q)>=15: raise HTTPException(429,'Demasiados intentos. Vuelve a intentar en un minuto.')
        q.append(now)

@router.post('/auth/login')
def login(body:Login,request:Request):
    throttle(request)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        u=c.execute('SELECT * FROM users WHERE username=?',(body.username,)).fetchone()
        valid=verify_password(body.password,u['password_hash'] if u else DUMMY)
        if not u or not valid or not u['active']: raise HTTPException(401,'Usuario o contraseña incorrectos.')
        token=secrets.token_urlsafe(32); now=int(time.time())
        c.execute('DELETE FROM sessions WHERE expires<=?',(now,))
        c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),u['id'],now+TTL))
        return {'access_token':token,'token_type':'bearer','expires_in':TTL,'user':public(u)}

@router.get('/auth/me')
def me(u=Depends(current_user)): return u
@router.post('/auth/logout')
def logout(cred: HTTPAuthorizationCredentials | None=Depends(bearer)):
    if cred and len(cred.credentials)<=256:
        with db() as c: c.execute('DELETE FROM sessions WHERE token_hash=?',(digest(cred.credentials),))
    return {'ok':True}

@router.post('/auth/password')
def change_password(body:PasswordChange,u=Depends(current_user)):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT * FROM users WHERE id=?',(u['id'],)).fetchone()
        if not verify_password(body.current_password,row['password_hash']): raise HTTPException(400,'Contraseña actual incorrecta.')
        c.execute('UPDATE users SET password_hash=? WHERE id=?',(hash_password(body.new_password),u['id']))
        c.execute('DELETE FROM sessions WHERE user_id=?',(u['id'],))
    return {'ok':True}

@router.get('/admin/users')
def users(u=Depends(require('admin'))):
    with db() as c: return [public(r) for r in c.execute('SELECT * FROM users ORDER BY username')]
@router.post('/admin/users',status_code=201)
def create_user(body:NewUser,u=Depends(require('admin'))):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT 1 FROM users WHERE username=?',(body.username,)).fetchone(): raise HTTPException(409,'El nombre de usuario ya existe.')
        i=c.execute('INSERT INTO users(username,password_hash,role) VALUES(?,?,?)',(body.username,hash_password(body.password),body.role)).lastrowid
        return public(c.execute('SELECT * FROM users WHERE id=?',(i,)).fetchone())
@router.patch('/admin/users/{uid}')
def update_user(uid:int,body:UpdateUser,u=Depends(require('admin'))):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        old=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
        if not old: raise HTTPException(404,'Cuenta no encontrada.')
        role=body.role if body.role is not None else old['role']; active=int(body.active) if body.active is not None else old['active']
        if uid==u['id'] and (role!='admin' or not active): raise HTTPException(400,'No puedes desactivar ni quitar tu propio rol de administrador.')
        if old['role']=='admin' and old['active'] and (role!='admin' or not active) and c.execute("SELECT count(*) FROM users WHERE role='admin' AND active=1").fetchone()[0]<=1: raise HTTPException(400,'Debe quedar un administrador activo.')
        # No transferir accesos al cambiar de rol: retirar asignaciones incompatibles.
        if role!=old['role']:
            c.execute('UPDATE cases SET medico_id=NULL WHERE medico_id=?',(uid,))
            c.execute('UPDATE cases SET usuario_id=NULL WHERE usuario_id=?',(uid,))
        ph=hash_password(body.password) if body.password is not None else old['password_hash']
        c.execute('UPDATE users SET role=?,active=?,password_hash=? WHERE id=?',(role,active,ph,uid))
        if role!=old['role'] or active!=old['active'] or body.password is not None: c.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
        return public(c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone())

def setup():
    with db() as c:
        if c.execute("SELECT 1 FROM users WHERE role='admin' AND active=1").fetchone(): print('Administrador existente.'); return
    print('Primera ejecución: crea la cuenta administradora (sin contraseña predeterminada).')
    username=input('Usuario administrador [admin]: ').strip() or 'admin'
    if not re.fullmatch(USERNAME,username): raise SystemExit('Usuario inválido: 3–32 caracteres, empieza con letra.')
    password=getpass.getpass('Contraseña (mínimo 12 caracteres): ')
    if not 12<=len(password)<=128 or password!=getpass.getpass('Repetir contraseña: '): raise SystemExit('Contraseña inválida o no coincide. Vuelve a iniciar.')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute("SELECT 1 FROM users WHERE role='admin' AND active=1").fetchone(): raise SystemExit('Ya existe un administrador.')
        if c.execute('SELECT 1 FROM users WHERE username=?',(username,)).fetchone(): raise SystemExit('Nombre ocupado; elige otro.')
        c.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,'admin')",(username,hash_password(password)))
    print('Cuenta administradora creada.')

if __name__=='__main__':
    if sys.argv[1:]==['setup']: setup()
    else: raise SystemExit('Uso: python -m app.auth setup')
