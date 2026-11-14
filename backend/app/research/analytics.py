"""CPU-friendly research analytics. No clinical decisions. Input measurements retain provenance."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from statistics import median
import math

METRICS = ('heart_rate_bpm','spo2_percent','sleep_duration_hours','stress_score','activity_minutes','respiration_rate_bpm')


def numeric(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)


def robust_baseline(records, metric, window=28, minimum=7, exclude_latest=True):
    """Consecutive most recent good records, excluding current to prevent baseline leakage."""
    eligible = [r for r in records if r.get('quality_status')=='ok' and numeric(r.get(metric))]
    eligible.sort(key=lambda r:r['timestamp_utc'])
    if exclude_latest and eligible: eligible=eligible[:-1]
    selected=eligible[-window:]
    values=[float(r[metric]) for r in selected]
    if len(values)<minimum:
        return {'metric':metric,'sufficient':False,'count':len(values),'required':minimum,'median':None,'mad':None,'confidence':round(min(1,len(values)/minimum),3),'window':window}
    med=median(values); mad=median([abs(v-med) for v in values]);
    return {'metric':metric,'sufficient':True,'count':len(values),'required':minimum,'median':round(med,3),'mad':round(mad,3),'confidence':round(min(1,len(values)/window),3),'window':window}


def ewma(values, alpha=.3):
    if not 0<alpha<=1:raise ValueError('alpha must be in (0,1]')
    state=None; output=[]
    for v in values:
        if not numeric(v):output.append(None if state is None else round(state,4));continue
        state=float(v) if state is None else alpha*float(v)+(1-alpha)*state
        output.append(round(state,4))
    return output


def cusum(values, reference, slack=1.0, threshold=5.0):
    if slack<0 or threshold<=0:raise ValueError('invalid CUSUM settings')
    pos=neg=0.; result=[]
    for x in values:
        if not numeric(x):result.append({'up':False,'down':False,'missing':True});continue
        pos=max(0.,pos+float(x)-reference-slack)
        neg=max(0.,neg+reference-float(x)-slack)
        result.append({'up':pos>threshold,'down':neg>threshold,'missing':False,'positive_sum':round(pos,3),'negative_sum':round(neg,3)})
    return result


def evaluate(records, metric, window=28, minimum=7, z_limit=3.5):
    ordered=sorted(records,key=lambda r:r['timestamp_utc'])
    base=robust_baseline(ordered,metric,window,minimum)
    if not ordered:return {'metric':metric,'status':'insufficient_data','baseline':base,'quality':'missing','algorithm':'rolling_median_MAD'}
    current=ordered[-1]; value=current.get(metric); quality=current.get('quality_status','missing')
    if quality!='ok' or not numeric(value):return {'metric':metric,'status':'unassessable','baseline':base,'quality':quality,'algorithm':'rolling_median_MAD','current':value}
    if not base['sufficient']:return {'metric':metric,'status':'insufficient_data','baseline':base,'quality':quality,'current':value,'algorithm':'rolling_median_MAD'}
    med=base['median']; mad=base['mad']; deviation=round(float(value)-med,3)
    # A constant baseline provides no reliable distributional scale; do not call a zero MAD reliable.
    rz=round(deviation/(1.4826*mad),3) if mad and mad>0 else None
    status='review' if rz is not None and abs(rz)>z_limit else ('uncertain' if rz is None else 'stable')
    history=[r.get(metric) for r in ordered[-window:]]
    return {'metric':metric,'status':status,'baseline':base,'quality':quality,'current':value,'deviation':deviation,'robust_z':rz,'ewma':ewma(history)[-1], 'algorithm':'rolling_median_MAD','direction':'up' if deviation>0 else 'down' if deviation<0 else 'unchanged'}


def fuse(records, mission_phase='transit', window=28, minimum=7):
    results=[evaluate(records,m,window,minimum) for m in METRICS if any(m in r for r in records)]
    concern=[r for r in results if r['status']=='review']
    inadequate=[r for r in results if r['status'] in ('unassessable','insufficient_data','uncertain')]
    level='review_recommended' if concern else 'informational'
    return {'status':level,'workflow_level_not_clinical_triage':True,'mission_phase':mission_phase,'indicators':results,'supporting_metrics':[x['metric'] for x in concern], 'uncertain_metrics':[x['metric'] for x in inadequate], 'explanation': ('Personal baseline deviations detected: '+', '.join(x['metric'] for x in concern)) if concern else 'No assessable personalized deviation exceeded the illustrative setting; this does not establish safety.', 'recommended_action':'Verify measurements and consult approved mission medical procedures when concerned.' if concern else 'Continue routine monitoring; review missing or uncertain measurements.'}


def parse_utc(s):
    dt=datetime.fromisoformat(s.replace('Z','+00:00'))
    if dt.tzinfo is None:raise ValueError('timestamp must include timezone')
    return dt.astimezone(timezone.utc)


def validate_series(rows, sample_rate_hz=None):
    if sample_rate_hz is not None and (not numeric(sample_rate_hz) or sample_rate_hz<=0):raise ValueError('sample frequency must be >0')
    errors=[]; missing=0; seen=set(); previous=None
    for i,r in enumerate(rows):
        try:ts=parse_utc(r['timestamp_utc'])
        except (KeyError,ValueError,TypeError):errors.append({'row':i,'error':'invalid_timestamp'});continue
        if ts in seen:errors.append({'row':i,'error':'duplicate_timestamp'})
        seen.add(ts)
        if previous is not None and ts<previous:errors.append({'row':i,'error':'out_of_order'})
        previous=ts
        if r.get('quality_status')!='ok':missing+=1
    return {'records':len(rows),'flagged_quality_rows':missing,'issues':errors,'sampling_frequency_hz':sample_rate_hz,'valid':not errors}
