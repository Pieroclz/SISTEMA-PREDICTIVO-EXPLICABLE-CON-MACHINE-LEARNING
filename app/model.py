"""Inferencia experimental, calibración y explicaciones aditivas."""
import numpy as np
from .data import FEATURES, vector


def logit(p):
    p = np.clip(np.asarray(p,dtype=float),1e-7,1-1e-7)
    return np.log(p/(1-p))


def calibrate(calibrator, p):
    return calibrator.predict_proba(logit(p).reshape(-1,1))[:,1]


def explain(pipe, x):
    if 'lr' in pipe.named_steps:
        lr=pipe.named_steps['lr']
        z=pipe.named_steps['scale'].transform(x)[0]
        return 'contribuciones_lineales_aditivas', 'logit_original', float(lr.intercept_[0]), z*lr.coef_[0]
    if 'rf' in pipe.named_steps:
        import shap
        explainer=shap.TreeExplainer(pipe.named_steps['rf'], feature_perturbation='tree_path_dependent')
        values=explainer(x)
        return 'TreeSHAP', 'probabilidad_original', float(values.base_values[0,1]), np.asarray(values.values[0,:,1])
    if 'xgb' in pipe.named_steps:
        from xgboost import DMatrix
        v=pipe.named_steps['xgb'].get_booster().predict(DMatrix(x),pred_contribs=True)[0]
        return 'TreeSHAP_nativo_XGBoost', 'logit_original', float(v[-1]), np.asarray(v[:-1])
    raise ValueError('Algoritmo no compatible')


def predict(artifact,row):
    if artifact.get('version')!=3 or artifact['features']!=FEATURES:
        raise ValueError('Modelo incompatible; entrenar la versión 3.')
    x=np.array([vector(row,artifact['median_age'])],dtype=float)
    pipe=artifact['pipeline']; raw=float(pipe.predict_proba(x)[0,1]); threshold=artifact['threshold']
    p=float(calibrate(artifact['calibrator'],[raw])[0])
    method,scale,base,contrib=explain(pipe,x)
    reconstructed=float(base+contrib.sum())
    expected=float(logit(raw)) if scale=='logit_original' else raw
    if not np.isclose(reconstructed,expected,atol=2e-4,rtol=1e-4):
        raise RuntimeError('La explicación no reconstruye la puntuación original.')
    return {'algoritmo':artifact['algorithm'],'probabilidad_estimada':p,
        'puntuacion_original':raw,'umbral_experimental':threshold,'clase_estimada':int(p>=threshold),
        'controles_previos_utilizados':len(row.get('historial',[])),
        'metodo_explicacion':method,'escala_explicacion':scale,'valor_base':base,
        'suma_explicacion':reconstructed,
        'explicacion':[{'variable':n,'valor':float(x[0,i]),'aporte':float(contrib[i])}
                       for i,n in sorted(enumerate(FEATURES),key=lambda t:abs(contrib[t[0]]),reverse=True)],
        'aviso':'Prototipo de investigación. Calibración interna no validada clínicamente. Las explicaciones corresponden al modelo original, no a la probabilidad calibrada; no son causales. No usar para diagnóstico, tratamiento ni decisiones clínicas.'}
