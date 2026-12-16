"""Importación privada de los cuatro cortes y el padrón anual. Sin DNI persistidos."""
import argparse, json, sqlite3, os
from collections import defaultdict, Counter
from contextlib import closing
from pathlib import Path
from datetime import date
from .data import load_workbook, as_date, dni, normalized, parse_bp, age_at, uncontrolled

DEFAULT_DB=Path('artifacts/historico.sqlite3')
EXPECTED={(2024,10),(2024,11),(2025,7),(2025,8)}

def build(annual, folder, output):
    records=defaultdict(list); demographics=defaultdict(set); ids={}; audit={'hojas':{},'advertencias':[], 'fuentes':{},'conteos':{}}
    counts=Counter()
    def add_rows(ws, epoch, start, year, months, source):
        local=Counter()
        for row in ws.iter_rows(min_row=start,max_col=39,values_only=True):
            if not any(v is not None and str(v).strip() for v in row): continue
            raw=dni(row[1]);
            if not raw: local['sin_dni_valido']+=1; continue
            if normalized(row[25]) not in ('X','I10X','I10'): local['sin_hta']+=1; continue
            pid=ids.setdefault(raw,len(ids)+1)
            birth=as_date(row[13],epoch); sex=normalized(row[16]); sex=sex if sex in ('F','M') else None
            demographics[pid].add((birth,sex))
            for m in months:
                v=row[26+m]
                if v is None or not str(v).strip(): continue
                bp=parse_bp(v)
                if not bp: local['invalidos']+=1; continue
                key=(pid,year,m)
                if source!='padron_2025':
                    old={r[:2] for r in records[key]}
                    local['duplicados' if bp in old else 'conflictos' if old else 'nuevos']+=1
                records[key].append((*bp,source)); local['validos']+=1
        audit['fuentes'][source]=dict(local)
    w=load_workbook(annual,read_only=True,data_only=True)
    try:
        for year in (2025,2026):
            if str(year) not in w.sheetnames: continue
            s=w[str(year)]; header=next(s.iter_rows(min_row=16,max_row=16,min_col=28,max_col=39,values_only=True)); dates=[as_date(v,w.epoch) for v in header]
            ok=all(d and d.year==year and d.month==i for i,d in enumerate(dates,1))
            audit['hojas'][str(year)]={'encabezado_coincide':ok,'incluida':ok,'meses_encabezado':[d.isoformat() if d else None for d in dates]}
            if not ok: audit['advertencias'].append(f'{year}: encabezados inconsistentes; excluido hasta verificar.'); continue
            add_rows(s,w.epoch,17,year,range(1,13),f'padron_{year}')
    finally: w.close()
    seen=set()
    for p in sorted(Path(folder).glob('*.xlsx')):
        w=load_workbook(p,read_only=True,data_only=True)
        try:
            s=w.worksheets[0]; dt=as_date(s['C10'].value,w.epoch); ym=(dt.year,dt.month) if dt else None
            header=next(s.iter_rows(min_row=15,max_row=15,min_col=28,max_col=39,values_only=True))
            if ym not in EXPECTED or ym in seen or tuple(header)!=tuple(range(1,13)) or 'COCHAMAL' not in normalized(s['T8'].value): raise ValueError(f'Corte no esperado o estructura incorrecta: {p.name}')
            seen.add(ym); source=f'cochamal_{dt:%Y-%m}'
            add_rows(s,w.epoch,16,dt.year,[dt.month],source)
            audit['fuentes'][source].update(archivo=p.name,fecha_corte=dt.isoformat())
        finally:w.close()
    if seen!=EXPECTED: raise ValueError('Faltan cortes requeridos.')
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True); tmp=output.with_suffix('.tmp'); tmp.unlink(missing_ok=True)
    c=sqlite3.connect(tmp)
    try:
        c.executescript('''CREATE TABLE observaciones(paciente INTEGER NOT NULL, mes TEXT NOT NULL, pas INTEGER NOT NULL, pad INTEGER NOT NULL, fuente TEXT NOT NULL, PRIMARY KEY(paciente,mes,pas,pad,fuente));
        CREATE TABLE controles(paciente INTEGER NOT NULL, mes TEXT NOT NULL, pas INTEGER NOT NULL, pad INTEGER NOT NULL, edad INTEGER, sexo TEXT, PRIMARY KEY(paciente,mes));
        CREATE TABLE conflictos(paciente INTEGER NOT NULL, mes TEXT NOT NULL, PRIMARY KEY(paciente,mes));
        CREATE TABLE auditoria(id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL);''')
        for (pid,y,m),obs in records.items():
            if not obs: continue
            mes=date(y,m,1).isoformat(); bps={r[:2] for r in obs}
            c.executemany('INSERT OR IGNORE INTO observaciones VALUES(?,?,?,?,?)',[(pid,mes,*r) for r in obs])
            counts['duplicados_exactos']+=len(obs)-len(bps)
            if len(bps)!=1:
                c.execute('INSERT INTO conflictos VALUES(?,?)',(pid,mes));counts['meses_en_conflicto']+=1; continue
            births={b for b,s in demographics[pid] if b}; sexes={s for b,s in demographics[pid] if s}; birth=next(iter(births)) if len(births)==1 else None; sex=next(iter(sexes)) if len(sexes)==1 else None
            c.execute('INSERT INTO controles VALUES(?,?,?,?,?,?)',(pid,mes,*next(iter(bps)),age_at(birth,y,m),sex))
        audit['conteos']=dict(counts)
        audit['advertencias']+=['Solo se incorporan las columnas de los cuatro meses solicitados.','Los conflictos se conservan en observaciones, pero se excluyen de controles y del entrenamiento.','2024 es histórico adicional; la matriz prevé 2025–2026.']
        c.execute('INSERT INTO auditoria VALUES(1,?)',(json.dumps(audit,ensure_ascii=False),));c.commit()
    finally:c.close()
    os.replace(tmp,output)
    try:os.chmod(output,0o600)
    except OSError:pass
    return summary(output)

def connect(path):
    c=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c

def summary(path=DEFAULT_DB):
    with closing(connect(path)) as c:
        a=json.loads(c.execute('SELECT payload FROM auditoria').fetchone()[0]); a['controles_validos'],a['pacientes_con_control']=c.execute('SELECT count(*),count(DISTINCT paciente) FROM controles').fetchone()
        a['por_mes']=[dict(r) for r in c.execute("SELECT substr(mes,1,7) mes,count(*) n,sum(pas>=140 OR pad>=90) no_controlados,round(avg(pas),2) pas_media,round(avg(pad),2) pad_media FROM controles GROUP BY 1 ORDER BY 1")]
        # API únicamente expone agregados con al menos diez mediciones.
        a['resumen_mensual']=[r for r in a['por_mes'] if r['n']>=10]
        a['conflictos_por_mes']=[dict(r) for r in c.execute('SELECT substr(mes,1,7) mes,count(*) n FROM conflictos GROUP BY 1 ORDER BY 1')]
    return a

def load_database_pairs(path, include_2024=False):
    a=summary(path); timelines=defaultdict(list); pairs=[]
    with closing(connect(path)) as c:
        for r in c.execute('SELECT * FROM controles WHERE mes>=? ORDER BY paciente,mes',('2024-01-01' if include_2024 else '2025-01-01',)):
            timelines[r['paciente']].append(dict(r))
    for pid,rows in timelines.items():
        for i,r in enumerate(rows[:-1]):
            n=rows[i+1];pairs.append(dict(grupo=pid,mes=r['mes'],sistolica=r['pas'],diastolica=r['pad'],edad=r['edad'],sexo=r['sexo'],historial=[dict(mes=h['mes'],sistolica=h['pas'],diastolica=h['pad']) for h in rows[:i]],objetivo=uncontrolled(n['pas'],n['pad'])))
    a['controles_validos']=sum(map(len,timelines.values()));a['pacientes_con_control']=len(timelines);a['pacientes_con_pares']=len({p['grupo'] for p in pairs});a['pares']=len(pairs);a['positivos']=sum(p['objetivo'] for p in pairs);a['periodo_entrenamiento']='2024–2025 exploratorio ampliado' if include_2024 else '2025–2026 (2026 excluido)'
    a['resumen_mensual']=[r for r in a['resumen_mensual'] if include_2024 or r['mes']>='2025-01']
    a['por_mes']=[{'mes':r['mes'],'n':r['n']} for r in a['por_mes'] if include_2024 or r['mes']>='2025-01']
    return pairs,a

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--excel',type=Path,default=Path('data/PADRON DNT MR LONGAR.xlsx'));p.add_argument('--cochamal',type=Path,default=Path('data/cochamal'));p.add_argument('--output',type=Path,default=DEFAULT_DB);args=p.parse_args();print(json.dumps(build(args.excel,args.cochamal,args.output),ensure_ascii=False,indent=2))
