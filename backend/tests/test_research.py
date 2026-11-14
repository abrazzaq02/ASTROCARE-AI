from fastapi.testclient import TestClient
from app.main import app

def test_nasa_research_catalog():
    c=TestClient(app)
    r=c.get('/api/research/catalog')
    assert r.status_code==200
    obj=r.json()
    assert obj['measurements_imported']==0
    accessions={x['accession'] for x in obj['records']}
    assert {'OSD-569','OSD-570','OSD-571'} <= accessions
    assert obj['dashboard_data_origin']=='SIMULATED'

def test_research_quality_disclosures():
    r=TestClient(app).get('/api/research/quality')
    assert r.status_code==200
    assert r.json()['status']=='metadata_only'
    assert r.json()['research_measurements_imported']==0
