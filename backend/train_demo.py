"""Train an unsupervised anomaly detector ON SIMULATED DATA ONLY.
This proves the ML pipeline runs, not medical efficacy, and NEVER replaces rules.
"""
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix
from app.main import initialize,rows,AST

initialize()
records=rows(AST['id']); fields=['heart_rate_bpm','spo2_percent','sleep_duration_hours','stress_score','activity_minutes']
X=np.array([[r[k] for k in fields] for r in records],dtype=float)
model=IsolationForest(n_estimators=100,contamination=0.08,random_state=42)
pred=model.fit_predict(X)
output={'training_dataset':'ASTROCARE-DEMO-V1','training_origin':'SIMULATED ONLY','samples':len(X),'features':fields,'anomalies_flagged':int((pred==-1).sum()),'method':'IsolationForest','medical_validation':'NONE','warning':'Not a medical risk model; labels are not clinical ground truth.'}
p=Path(__file__).resolve().parents[1]/'data'/'training_report.json';p.write_text(json.dumps(output,indent=2))
print(json.dumps(output,indent=2))
