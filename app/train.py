"""Entrenamiento exploratorio con selección por validación cruzada por paciente."""
import argparse
import json
import os
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score,
                             roc_curve, balanced_accuracy_score)
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .data import load_pairs
from .model import calibrate, logit
from .statistics import paired_delong
from .data import FEATURES, vector
from xgboost import XGBClassifier
from sklearn.metrics import brier_score_loss, log_loss


def scores(y, p, cls):
    cm = confusion_matrix(y, cls, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    return {
        'auc_roc': float(roc_auc_score(y, p)),
        'sensibilidad': float(recall_score(y, cls, zero_division=0)),
        'especificidad': float(tn / (tn + fp)) if tn + fp else 0.0,
        'valor_predictivo_positivo': float(precision_score(y, cls, zero_division=0)),
        'exactitud': float(accuracy_score(y, cls)),
        'exactitud_balanceada': float(balanced_accuracy_score(y, cls)),
        'f1': float(f1_score(y, cls, zero_division=0)),
        'matriz_confusion': cm.tolist(),
    }


def median_age(pairs, indices):
    ages = [pairs[i]['edad'] for i in indices if pairs[i]['edad'] is not None]
    return float(np.median(ages)) if ages else 60.0


def matrix(pairs, indices, age):
    x = np.array([pairs[i]['_vector'] for i in indices], dtype=float)
    x[x[:,6]==1,5]=age
    return x


def make_model(name, y):
    if name.startswith('regresion_logistica'):
        weight = 'balanced' if name.endswith('balanceada') else None
        return Pipeline([
            ('scale', StandardScaler()),
            ('lr', LogisticRegression(class_weight=weight, max_iter=2000, random_state=42)),
        ])
    if name in ('random_forest_balanceado', 'random_forest_balanceado_profundo'):
        return Pipeline([('rf', RandomForestClassifier(
            n_estimators=160, max_depth=5 if name.endswith('balanceado') else 9,
            min_samples_leaf=10 if name.endswith('balanceado') else 5,
            class_weight='balanced_subsample', random_state=42, n_jobs=2,
        ))])
    if name in ('xgboost','xgboost_balanceado'):
        weight = float((y==0).sum()/(y==1).sum()) if name.endswith('balanceado') else 1.
        return Pipeline([('xgb',XGBClassifier(n_estimators=160,max_depth=3,
            learning_rate=.035,min_child_weight=5,subsample=.85,colsample_bytree=.85,
            reg_lambda=5,scale_pos_weight=weight,eval_metric='logloss',
            tree_method='hist',random_state=42,n_jobs=2))])
    raise ValueError('Algoritmo desconocido')


def select_threshold(y, p, target):
    """Mayor especificidad con sensibilidad >= meta, exclusivamente en OOF."""
    fpr, tpr, thresholds = roc_curve(y, p, drop_intermediate=False)
    eligible = np.flatnonzero(np.isfinite(thresholds) & (tpr >= target))
    if not len(eligible):
        raise ValueError('No existe umbral elegible en validación.')
    best = max(eligible, key=lambda i: (1 - fpr[i], thresholds[i]))
    return float(thresholds[best])


def patient_folds(y, groups, train, max_splits=5):
    for n in range(max_splits,1,-1):
        if len(set(groups[train])) < n:
            continue
        splitter = StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=42)
        folds = [(train[a], train[b], b) for a, b in splitter.split(train, y[train], groups[train])]
        if all(len(set(y[a])) == 2 and len(set(y[b])) == 2 and
               not (set(groups[a]) & set(groups[b])) for a, b, _ in folds):
            return folds
    raise SystemExit('No se pudo crear validación por paciente con ambas clases.')


def fit_model(name,pairs,y,indices):
    age=median_age(pairs,indices)
    estimator=make_model(name,y[indices])
    estimator.fit(matrix(pairs,indices,age),y[indices])
    return estimator,age


def raw_oof(name,pairs,y,indices,folds):
    oof=np.full(len(indices),np.nan)
    for a,b,pos in folds:
        est,age=fit_model(name,pairs,y,a)
        oof[pos]=est.predict_proba(matrix(pairs,b,age))[:,1]
    if not np.isfinite(oof).all(): raise RuntimeError('Validación incompleta')
    return oof


def fit_calibrator(y,p):
    cal=LogisticRegression(C=10,max_iter=1000,random_state=42)
    return cal.fit(logit(p).reshape(-1,1),y)


def calibration_metrics(y,p):
    return {'brier':float(brier_score_loss(y,p)), 'log_loss':float(log_loss(y,p,labels=[0,1]))}


def main():
    parser = argparse.ArgumentParser(description='Entrenamiento local HTA v3, solo investigación')
    inputs=parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--excel', type=Path)
    inputs.add_argument('--historical-db', type=Path)
    parser.add_argument('--incluir-2024', action='store_true', help='Solo análisis ampliado exploratorio, fuera del periodo de la matriz')
    parser.add_argument('--output', type=Path, default=Path('artifacts'))
    args = parser.parse_args()
    if args.historical_db:
        from .historical import load_database_pairs
        pairs,audit=load_database_pairs(args.historical_db,args.incluir_2024)
    else:
        if args.incluir_2024: parser.error('--incluir-2024 requiere --historical-db')
        pairs,audit=load_pairs(args.excel)
    if len(pairs) < 20 or audit['pacientes_con_pares'] < 5:
        raise SystemExit('Datos insuficientes para una evaluación por paciente.')
    for row in pairs: row['_vector']=vector(row,60.)
    y = np.array([p['objetivo'] for p in pairs]); groups = np.array([p['grupo'] for p in pairs])
    train, test = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42).split(pairs, y, groups))
    if len(set(y[train])) < 2 or len(set(y[test])) < 2:
        raise SystemExit('La partición carece de las dos clases.')
    assert not (set(groups[train]) & set(groups[test]))
    folds = patient_folds(y, groups, train)
    target = .70
    names = ['regresion_logistica', 'regresion_logistica_balanceada',
             'random_forest_balanceado', 'random_forest_balanceado_profundo', 'xgboost', 'xgboost_balanceado']
    candidates = {}; raw_predictions={}
    for name in names:
        print(f'Validando {name}...',flush=True)
        oof=raw_oof(name,pairs,y,train,folds)
        raw_predictions[name]=oof
        threshold=select_threshold(y[train],oof,target)
        candidates[name]={'umbral_original':threshold,**scores(y[train],oof,oof>=threshold)}
    name=max(names,key=lambda n:(candidates[n]['auc_roc'],candidates[n]['especificidad']))
    # Calibración anidada por paciente, condicionada al algoritmo seleccionado.
    print(f'Calibrando {name} por paciente...',flush=True)
    calibrated_oof=np.full(len(train),np.nan)
    for a,b,pos in folds:
        inner=patient_folds(y,groups,a,max_splits=3)
        inner_p=raw_oof(name,pairs,y,a,inner)
        cal=fit_calibrator(y[a],inner_p)
        est,age=fit_model(name,pairs,y,a)
        raw=est.predict_proba(matrix(pairs,b,age))[:,1]
        calibrated_oof[pos]=calibrate(cal,raw)
    threshold=select_threshold(y[train],calibrated_oof,target)
    calibrator=fit_calibrator(y[train],raw_predictions[name])
    pipe,age=fit_model(name,pairs,y,train)
    raw_test=pipe.predict_proba(matrix(pairs,test,age))[:,1]
    p=calibrate(calibrator,raw_test)
    bp = np.array([max(pairs[i]['sistolica']/140, pairs[i]['diastolica']/90) for i in test])
    bp_oof = np.array([max(pairs[i]['sistolica']/140, pairs[i]['diastolica']/90) for i in train])
    # Bootstrap agrupado para la diferencia de AUC (exploratorio).
    rng = np.random.default_rng(42); tg = groups[test]
    idxs = [np.flatnonzero(tg == g) for g in np.unique(tg)]; diffs = []
    for _ in range(1000):
        ii = np.concatenate([idxs[j] for j in rng.integers(0, len(idxs), len(idxs))])
        yy = y[test][ii]
        if len(np.unique(yy)) == 2:
            diffs.append(roc_auc_score(yy, p[ii]) - roc_auc_score(yy, bp[ii]))
    report = {
        'estado': 'exploratorio_no_validado_clinicamente', 'auditoria': audit,
        'particion': {'pares_entrenamiento': len(train), 'pares_prueba': len(test),
                      'pacientes_entrenamiento': len(set(groups[train])), 'pacientes_prueba': len(set(groups[test])),
                      'pacientes_compartidos': 0, 'positivos_prueba': int(y[test].sum())},
        'seleccion': {'algoritmo': name, 'umbral_experimental': threshold,
                      'meta_sensibilidad_validacion': target, 'pliegues': len(folds),
                      'criterio': 'Mayor AUC-ROC OOF original; umbral de máxima especificidad con sensibilidad >= 0.70 en OOF calibrado anidado.',
                      'validacion_calibrada':scores(y[train],calibrated_oof,calibrated_oof>=threshold),
                      'comparacion_validacion': candidates,
                      'linea_base_validacion': scores(y[train], bp_oof, bp_oof >= 1)},
        'modelo': scores(y[test], p, p >= threshold),
        'curvas_roc': {label: [{'fpr':float(x),'tpr':float(yv)} for x,yv in zip(*roc_curve(y[test], val)[:2])] for label,val in [('modelo',p),('linea_base',bp)]},
        'calibracion': {'metodo':'sigmoide sobre logit, validacion agrupada anidada',
            'validacion_original':calibration_metrics(y[train],raw_predictions[name]),
            'validacion_calibrada':calibration_metrics(y[train],calibrated_oof),
            'prueba_original':calibration_metrics(y[test],raw_test),
            'prueba_calibrada':calibration_metrics(y[test],p)},
        'variables_predictoras': FEATURES,
        'linea_base_ultima_presion': scores(y[test], bp, bp >= 1),
        'linea_base_umbral_validado': {'umbral':select_threshold(y[train],bp_oof,target),
            **scores(y[test],bp,bp>=select_threshold(y[train],bp_oof,target))},
        'delong_clasico_no_ajustado':paired_delong(y[test],p,bp),
        'diferencia_auc_ic95_bootstrap_paciente': list(map(float, np.percentile(diffs, [2.5, 97.5]))) if diffs else None,
        'notas': [
            'Selección de modelo y umbral solo en validación cruzada agrupada dentro de entrenamiento; imputación y escalado ajustados por pliegue.',
            'La sensibilidad >= 0.70 se busca en validación, no se garantiza en prueba.',
            'El conjunto de prueba de 2025 ya fue consultado en versiones previas: sus resultados son exploratorios, no confirmatorios. Requiere una nueva evaluación independiente.',
            'Calibración interna experimental, no validada clínicamente. Selección del algoritmo y umbral en entrenamiento; métricas OOF de selección potencialmente optimistas.',
            'Las características históricas utilizan solo controles hasta el actual. No se incluyen identificadores ni datos del siguiente control.',
            'El objetivo es el siguiente control registrado, no necesariamente el siguiente mes.',
            'SUS y desempeño humano requieren participantes reales; DeLong clásico es informativo por controles repetidos; priorizar bootstrap agrupado. Sin validación externa.',
            'AUC de referencia utiliza max(PAS/140, PAD/90). Fecha mensual aproximada.',
        ],
    }
    args.output.mkdir(parents=True, exist_ok=True)
    mp = args.output / 'model.joblib'; rp = args.output / 'metrics.json'
    joblib.dump({'version':3,'calibrator':calibrator,'pipeline': pipe, 'median_age': age, 'features': FEATURES,
                 'threshold': threshold, 'algorithm': name, 'report': report}, mp)
    rp.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    for path in (mp, rp):
        try: os.chmod(path, 0o600)
        except OSError: pass
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
