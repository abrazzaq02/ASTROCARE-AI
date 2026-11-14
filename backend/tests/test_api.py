import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['DATABASE_PATH']=str(Path(__file__).parent/'test.sqlite3')
from fastapi.testclient import TestClient
from app.main import app,analyze

def test_health():
    with TestClient(app) as c:
        assert c.get('/api/health').status_code==200
        assert c.get('/api/health/summary/AST-042').json()['count']>=90

def test_alerts_ack():
    with TestClient(app) as c:
        data=c.get('/api/alerts/AST-042').json()
        assert len(data)>0
        assert c.post(f"/api/alerts/{data[0]['id']}/acknowledge").json()['acknowledged']

def test_cross_astronaut_denied():
    with TestClient(app) as c:assert c.get('/api/health/readings/OTHER').status_code==404

def test_validation():
    with TestClient(app) as c:
        invalid={'astronaut_id':'AST-042','timestamp_utc':'2026-11-02T08:00:00Z','spo2_percent':110}
        assert c.post('/api/health/readings',json=invalid).status_code==422

def test_risk_missing():
    assert analyze({'quality_status':'ok','heart_rate_bpm':None},[])['status']=='NORMAL'
    assert analyze({'quality_status':'ok','heart_rate_bpm':130},[])['status']=='WATCH'

def test_assistant_offline():
    with TestClient(app) as c:
        j=c.post('/api/ai/chat',json={'question':'What about my sleep?'}).json()
        assert j['mode']=='deterministic_offline_fallback' and 'simulated' in j['answer'].lower()
