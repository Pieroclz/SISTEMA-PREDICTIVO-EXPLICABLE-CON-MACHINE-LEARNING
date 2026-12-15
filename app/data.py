"""Lectura del padrón original: no exporta identificadores ni filas clínicas."""
from collections import Counter, defaultdict
from datetime import date, datetime
import hashlib, hmac, re, secrets
from openpyxl import load_workbook
import numpy as np
from openpyxl.utils.datetime import from_excel

MONTH_COLS = range(28, 40)  # AB:AM
BP = re.compile(r'(?<![\d/])(\d{2,3})\s*/\s*(\d{2,3})(?![\d/])')

def parse_bp(value):
    if not isinstance(value, str):
        return None
    matches = BP.findall(value)
    if len(matches) != 1:
        return None
    s, d = map(int, matches[0])
    # Filtro técnico de plausibilidad, no criterio clínico de diagnóstico.
    return (s, d) if 60 <= s <= 260 and 30 <= d <= 160 and s > d else None

def normalized(value):
    return str(value).strip().upper() if value is not None else ''

def dni(value):
    v = normalized(value)
    if re.fullmatch(r'\d{1,8}(?:\.0+)?', v):
        v = v.split('.')[0].zfill(8)
        return v if v != '00000000' else None
    return None

def as_date(value, epoch):
    try:
        if isinstance(value, datetime): return value.date()
        if isinstance(value, date): return value
        if isinstance(value, (float, int)): return from_excel(value, epoch).date()
        if isinstance(value, str):
            for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y'):
                try: return datetime.strptime(value.strip(), fmt).date()
                except ValueError: pass
    except (ValueError, OverflowError, AttributeError): pass
    return None

def age_at(birth, year, month):
    if birth is None: return None
    at = date(year, month, 1)
    age = at.year - birth.year - ((at.month, at.day) < (birth.month, birth.day))
    return age if 18 <= age <= 120 else None

def uncontrolled(s, d):
    return int(s >= 140 or d >= 90)

def load_pairs(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    salt = secrets.token_bytes(32)
    group_indices = {}
    counts = Counter(); groups = defaultdict(list); demographics = defaultdict(set)
    audit = {'hojas': {}, 'advertencias': []}
    try:
        for year in (2025, 2026):
            if str(year) not in wb.sheetnames: continue
            ws = wb[str(year)]
            header = next(ws.iter_rows(min_row=16, max_row=16, min_col=28, max_col=39, values_only=True))
            dates = [as_date(v, wb.epoch) for v in header]
            valid_year = all(d and d.year == year and d.month == i for i,d in enumerate(dates, 1))
            # Los meses se interpretan por posición, nunca se inventan fechas de consulta.
            audit['hojas'][str(year)] = {'encabezado_coincide': valid_year, 'incluida': bool(valid_year), 'meses_encabezado': [d.isoformat() if d else None for d in dates]}
            if not valid_year:
                audit['advertencias'].append(f'{year}: fechas de encabezado no coinciden con el año/mes esperado; revisar origen y registros copiados.')
                continue
            for row in ws.iter_rows(min_row=17, max_col=39, values_only=True):
                if not any(v is not None and str(v).strip() for v in row): continue
                raw = dni(row[1])
                if not raw:
                    counts['filas_sin_dni_valido'] += 1; continue
                counts['filas_con_dni'] += 1
                if normalized(row[25]) not in ('X', 'I10X', 'I10'):
                    counts['filas_sin_marca_hta'] += 1; continue
                digest = hmac.new(salt, raw.encode(), hashlib.sha256).hexdigest()
                pid = group_indices.setdefault(digest, len(group_indices))
                birth = as_date(row[13], wb.epoch)
                sex = normalized(row[16]); sex = sex if sex in ('F','M') else None
                # Solo se usan características invariantes; se excluye medicación/riesgo
                # anual porque no tienen una fecha de disponibilidad inequívoca.
                demographics[pid].add((birth, sex))
                for month,col in enumerate(MONTH_COLS, 1):
                    v = row[col-1]
                    if v is None or not str(v).strip(): continue
                    counts['celdas_control_no_vacias'] += 1
                    bp = parse_bp(v)
                    if bp is None: counts['celdas_control_descartadas'] += 1; continue
                    groups[(pid, year, month)].append(bp)
    finally:
        wb.close()
    timelines = defaultdict(list)
    # Al hallar valores contradictorios en el mismo mes no se elige uno arbitrariamente.
    for (pid,y,m), bps in groups.items():
        if len(set(bps)) != 1:
            counts['meses_con_valores_en_conflicto'] += 1; continue
        counts['duplicados_exactos_mismo_mes'] += len(bps)-1
        timelines[pid].append((y,m,*bps[0]))
    pairs = []
    for pid, timeline in timelines.items():
        timeline.sort()
        births = {b for b,s in demographics[pid] if b is not None}
        sexes = {s for b,s in demographics[pid] if s is not None}
        birth = next(iter(births)) if len(births)==1 else None
        sex = next(iter(sexes)) if len(sexes)==1 else None
        for i, (y,m,s,d) in enumerate(timeline[:-1]):
            ny,nm,ns,nd = timeline[i+1]
            pairs.append({'grupo':pid, 'sistolica':s, 'diastolica':d,
                'historial': [ {'mes': date(hy,hm,1).isoformat(), 'sistolica':hs, 'diastolica':hd} for hy,hm,hs,hd in timeline[:i]],
                'mes':date(y,m,1).isoformat(), 'edad':age_at(birth,y,m), 'sexo':sex,
                'objetivo':uncontrolled(ns,nd)})
    # Resumen poblacional mensual: solo agregados de controles válidos.
    monthly = defaultdict(list)
    for timeline in timelines.values():
        for y,m,s,d in timeline:
            monthly[f'{y}-{m:02d}'].append((s,d))
    audit['resumen_mensual'] = [
        {'mes':month, 'n':len(values), 'pas_media':round(sum(s for s,d in values)/len(values),2),
         'pad_media':round(sum(d for s,d in values)/len(values),2),
         'no_controlados':sum(uncontrolled(s,d) for s,d in values)}
        for month,values in sorted(monthly.items()) if len(values)>=10]
    audit.update({'conteos':dict(counts), 'pacientes_con_control':len(timelines), 'controles_validos':sum(map(len,timelines.values())),
                  'pacientes_con_pares':len({p['grupo'] for p in pairs}), 'pares':len(pairs),
                  'positivos':sum(p['objetivo'] for p in pairs)})
    return pairs, audit


# Mismo transformador para entrenamiento e inferencia. El control actual se
# incluye en las ventanas; el siguiente control nunca se usa como predictor.
FEATURES = ['presion_sistolica_actual','presion_diastolica_actual',
    'cambio_sistolica','cambio_diastolica','tiene_control_previo',
    'edad','edad_desconocida','sexo_femenino','sexo_masculino',
    'media_sistolica_3','media_diastolica_3','desviacion_sistolica_3',
    'desviacion_diastolica_3','controles_previos','fraccion_previos_no_controlados',
    'meses_desde_previo','tendencia_sistolica_3_por_mes',
    'tendencia_diastolica_3_por_mes','presion_pulso','presion_arterial_media_estimada']


def month_number(v):
    d = date.fromisoformat(str(v)) if not isinstance(v,date) else v
    return d.year*12+d.month


def vector(row, median_age):
    s,d = row['sistolica'],row['diastolica']
    current = month_number(row['mes'])
    hist = sorted(row.get('historial',[]), key=lambda h: month_number(h['mes']))
    months = [month_number(h['mes']) for h in hist]
    if any(m>=current for m in months) or len(months)!=len(set(months)):
        raise ValueError('El historial debe contener meses únicos anteriores al actual.')
    ps,pd = (hist[-1]['sistolica'],hist[-1]['diastolica']) if hist else (s,d)
    recent = (hist+[row])[-3:]
    t = np.array([month_number(h['mes']) for h in recent],dtype=float)
    a = np.array([h['sistolica'] for h in recent],dtype=float)
    b = np.array([h['diastolica'] for h in recent],dtype=float)
    tc = t-t.mean()
    den = float(tc@tc)
    slope_a = float(tc@a/den) if den else 0.
    slope_b = float(tc@b/den) if den else 0.
    age,sex = row.get('edad'),row.get('sexo')
    return [s,d,s-ps,d-pd,int(bool(hist)),age if age is not None else median_age,
        int(age is None),int(sex=='F'),int(sex=='M'),float(a.mean()),float(b.mean()),
        float(a.std()),float(b.std()),len(hist),
        sum(uncontrolled(h['sistolica'],h['diastolica']) for h in hist)/len(hist) if hist else 0.,
        current-months[-1] if hist else 0,slope_a,slope_b,s-d,(s+2*d)/3]
