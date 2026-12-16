"""Almacenamiento local y migración aditiva de la base v5."""
import os, sqlite3
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def db():
    p=Path(os.getenv('HTA_DB_PATH','artifacts/research.sqlite3'))
    p.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(p, timeout=15); c.row_factory=sqlite3.Row
    try:
        c.execute('PRAGMA foreign_keys=ON')
        c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','medico','usuario')), active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)));
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, payload TEXT NOT NULL, created TEXT NOT NULL, medico_id INTEGER REFERENCES users(id), usuario_id INTEGER REFERENCES users(id));
        CREATE TABLE IF NOT EXISTS assessments(id INTEGER PRIMARY KEY, participant TEXT NOT NULL, case_code TEXT NOT NULL, phase TEXT NOT NULL, truth INTEGER NOT NULL, decision INTEGER NOT NULL, seconds REAL NOT NULL, UNIQUE(participant,case_code,phase));
        CREATE TABLE IF NOT EXISTS sus(participant TEXT PRIMARY KEY, answers TEXT NOT NULL, score REAL NOT NULL);''')
        # Serializar la migración para evitar carreras al abrir una base antigua.
        c.execute('BEGIN IMMEDIATE')
        cols={r['name'] for r in c.execute('PRAGMA table_info(cases)')}
        for col in ('medico_id','usuario_id'):
            if col not in cols: c.execute(f'ALTER TABLE cases ADD COLUMN {col} INTEGER REFERENCES users(id)')
        c.commit()
        yield c; c.commit()
    except Exception:
        c.rollback(); raise
    finally: c.close()
