"""Reproducible injected-deviation test. NOT an accuracy estimate on clinical datasets."""
import json
from datetime import datetime,timedelta,timezone
from pathlib import Path
from app.research.analytics import evaluate
start=datetime(2026,1,1,tzinfo=timezone.utc)
records=[{'timestamp_utc':(start+timedelta(days=i)).isoformat(),'quality_status':'ok','heart_rate_bpm':70+(i%4)} for i in range(45)]
scenarios={'steady':71,'injected_upward':100,'injected_downward':42,'missing':None,'suspect':101}
results={}
for name,value in scenarios.items():
 r=[dict(x) for x in records];r.append({'timestamp_utc':(start+timedelta(days=45)).isoformat(),'quality_status':'suspect' if name=='suspect' else 'ok','heart_rate_bpm':value})
 a=evaluate(r,'heart_rate_bpm');results[name]={'expected':'review' if name.startswith('injected_') else 'unassessable' if name=='suspect' else 'stable' if name=='steady' else 'unassessable','observed':a['status'],'robust_z':a.get('robust_z')}
report={'evaluation':'synthetic_controlled_injections_only','scope':'Robust median/MAD single metric; no medical test or subject-independent real model evaluation','tests':results,'matches':sum(v['expected']==v['observed'] for v in results.values()),'total':len(results),'limitations':['Deliberately simple patterns; no claim of clinical accuracy','CUSUM and EWMA exposed as experimental methods','Research-model WESAD macro F1, recall, precision remain untested']}
out=Path(__file__).resolve().parents[1]/'data'/'advanced_evaluation.json';out.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
