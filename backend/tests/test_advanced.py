from datetime import datetime,timedelta,timezone
import math,pytest
from fastapi.testclient import TestClient
from app.main import app
from app.research.analytics import robust_baseline,ewma,cusum,evaluate,validate_series
from app.research.signals import check_signal,estimate_rate
from dataset_adapters.adapters import process_bidmc_numerics

def records(n=24,spike=False):
 start=datetime(2026,9,1,tzinfo=timezone.utc)
 return [{'timestamp_utc':(start+timedelta(days=i)).isoformat(),'heart_rate_bpm':(100 if i==n-1 and spike else 70+(i%3)),'spo2_percent':98,'quality_status':'ok','source':'SIMULATED'} for i in range(n)]

def test_baseline_excludes_current():
 b=robust_baseline(records(spike=True),'heart_rate_bpm',window=20)
 assert b['sufficient'] and b['median']==71 and b['count']==20

def test_insufficient_data():
 assert robust_baseline(records(3),'heart_rate_bpm')['sufficient'] is False

def test_spike_detected():
 assert evaluate(records(spike=True),'heart_rate_bpm')['status']=='review'

def test_constant_mad_uncertain():
 r=records();[x.update(heart_rate_bpm=70) for x in r]
 assert evaluate(r,'heart_rate_bpm')['status']=='uncertain'

def test_missing_quality_not_anomaly():
 r=records(spike=True);r[-1]['quality_status']='suspect'
 assert evaluate(r,'heart_rate_bpm')['status']=='unassessable'

def test_cusum():
 assert any(x.get('up') for x in cusum([70]*10+[80]*5,70,slack=1,threshold=5))

def test_ewma_missing():
 assert ewma([10,None,20],.5)==[10,10,15]

def test_quality_timestamp():
 r=records();r[-1]['timestamp_utc']='invalid'
 assert not validate_series(r)['valid']

def test_signal_quality():
 assert check_signal([1,1,float('nan')],125)['missing_count']==1

def test_signal_rate():
 import numpy as np
 t=np.arange(0,30,1/125);x=np.sin(2*np.pi*1.2*t)
 assert estimate_rate(x,125)['rate_bpm'] is not None

def test_api_advanced():
 c=TestClient(app);r=c.post('/api/advanced/analyze',json={'astronaut_id':'AST-042','readings':records(spike=True)})
 assert r.status_code==200 and 'heart_rate_bpm' in r.json()['supporting_metrics']

def test_dataset_endpoint():
 assert TestClient(app).get('/api/advanced/datasets').status_code==200

def test_csv_adapter(tmp_path):
 p=tmp_path/'bidmc_01_Numerics.csv';p.write_text('Time [s],HR,SpO2\n0,70,98\n1,,97\n')
 result=process_bidmc_numerics(p,tmp_path/'processed')
 assert result['rows']==2 and 'raw_sha256' in result
 assert (tmp_path/'processed'/'bidmc_01_Numerics_processed.json').exists()
