"""Análisis exploratorio de investigación. La unidad humana es el profesional."""
import numpy as np
from scipy.stats import wilcoxon, norm


def paired_delong(y, model, baseline):
    """DeLong clásico pareado, no ajustado a controles repetidos por paciente."""
    y=np.asarray(y); p=np.asarray(model); b=np.asarray(baseline)
    vectors=[]; auc=[]
    for s in (p,b):
        dif=s[y==1,None]-s[y==0][None,:]
        kernel=(dif>0).astype(float)+.5*(dif==0)
        vectors.append((kernel.mean(axis=1),kernel.mean(axis=0)))
        auc.append(float(kernel.mean()))
    if min(len(vectors[0][0]),len(vectors[0][1]))<2:
        return {'p_unilateral':None,'aviso':'Clases insuficientes.'}
    vpos=vectors[0][0]-vectors[1][0]; vneg=vectors[0][1]-vectors[1][1]
    var=float(vpos.var(ddof=1)/len(vpos)+vneg.var(ddof=1)/len(vneg))
    delta=auc[0]-auc[1]
    z=delta/np.sqrt(var) if var>0 else None
    return {'diferencia_auc':delta,'z':float(z) if z is not None else None,
            'p_unilateral':float(norm.sf(z)) if z is not None else None,
            'p_bilateral':float(2*norm.sf(abs(z))) if z is not None else None,
            'aviso':'DeLong clásico no ajustado por paciente; informativo, no válido como prueba confirmatoria con controles repetidos. Priorizar IC bootstrap agrupado.'}


def signed_test(differences):
    d=np.asarray(differences,dtype=float)
    nz=int(np.count_nonzero(d))
    out={'n':len(d),'n_diferencias_no_nulas':nz,'diferencia_media':float(d.mean()) if len(d) else None,
         'p_unilateral':None,'metodo':'Wilcoxon de rangos con signo (alternativa: diferencia > 0)','alpha':.05,'estado':'datos_insuficientes'}
    if len(d)<2: return out
    if not nz: return {**out,'p_unilateral':1.,'estado':'sin_diferencias'}
    p=float(wilcoxon(d,alternative='greater',zero_method='wilcox',method='auto').pvalue)
    return {**out,'p_unilateral':p,'estado':'exploratorio','p_menor_alpha':p<.05}


def human_statistics(rows,susrows):
    def metric(rr,key):
        tp=sum(r['truth']==1 and r['decision']==1 for r in rr)
        if key=='I4': den=sum(r['truth']==1 for r in rr); return tp/den if den else None
        if key=='I5': den=sum(r['decision']==1 for r in rr); return tp/den if den else None
        return sum(r['seconds'] for r in rr)/len(rr)/60 if rr else None
    people=sorted({r['participant'] for r in rows}); results={}
    for key in ('I4','I5','I6'):
        changes=[]
        for person in people:
            pre=[r for r in rows if r['participant']==person and r['phase']=='pre']
            post=[r for r in rows if r['participant']==person and r['phase']=='post']
            if not pre or not post: continue
            a,b=metric(pre,key),metric(post,key)
            if a is not None and b is not None: changes.append(a-b if key=='I6' else b-a)
        results[key]={**signed_test(changes),'sentido':'pre - post (minutos)' if key=='I6' else 'post - pre (proporción)','participantes_excluidos':len(people)-len(changes)}
    results['I3']={**signed_test([r['score']-68 for r in susrows]),'sentido':'SUS - 68 puntos'}
    return results
