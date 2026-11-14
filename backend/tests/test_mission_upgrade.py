from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app.main import app

def test_space_weather_unavailable_or_verified(tmp_path,monkeypatch):
    monkeypatch.setattr('app.main.SPACE_CACHE',tmp_path/'donki-cache.json')
    from unittest.mock import patch
    class OfflineClient:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):return None
        async def get(self,*args,**kwargs):raise OSError('offline')
    with TestClient(app) as client:
        # Never interpret a real external network response as astronaut dosimetry.
        with patch('app.main.httpx.AsyncClient',return_value=OfflineClient()):
            data=client.get('/api/space-weather').json()
        assert data['status'] in ('unavailable','stale_cache')
        assert data['source']=='NASA DONKI'
        assert 'dose' in data['scope'].lower()

def test_vite_loopback_origin_is_allowed():
    with TestClient(app) as client:
        response=client.get('/api/health',headers={'Origin':'http://127.0.0.1:5173'})
        assert response.status_code==200
        assert response.headers['access-control-allow-origin']=='http://127.0.0.1:5173'

def test_donki_returns_source_linked_actual_event_shape(tmp_path,monkeypatch):
    from unittest.mock import patch
    monkeypatch.setattr('app.main.SPACE_CACHE',tmp_path/'donki-cache.json')
    class Response:
        status_code=200
        headers={}
        def raise_for_status(self):return None
        def json(self):
            return self.body
        def __init__(self,body):self.body=body
    class Client:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):return None
        async def get(self,url):
            kind=url.split('/DONKI/')[1].split('?')[0]
            return Response([event])
    event={'beginTime':'2026-11-10T12:00Z','peakTime':'2026-11-10T12:30Z','classType':'M2.1','flrID':'2026-11-10T1200'}
    with TestClient(app) as client:
        with patch('app.main.httpx.AsyncClient',return_value=Client()):
            data=client.get('/api/space-weather').json()
    assert data['status']=='verified'
    assert len(data['events'])==5
    flare=next(event for event in data['events'] if event['event_type']=='FLR')
    assert flare['event_time']=='2026-11-10T12:00Z'
    assert flare['classification']=='M2.1'
    assert flare['source_url'].startswith('https://api.nasa.gov/DONKI/FLR')

def test_nasa_power_validates_dates_and_keeps_scope_explicit(tmp_path,monkeypatch):
    from unittest.mock import patch
    monkeypatch.setattr('app.main.ROOT',tmp_path)
    class Response:
        status_code=200
        headers={}
        def raise_for_status(self):return None
        def json(self):
            return {'parameters':{'ALLSKY_SFC_SW_DWN':{'units':'kWh/m^2/day'}},
                    'properties':{'parameter':{'ALLSKY_SFC_SW_DWN':{'20261110':4.2}}}}
    class Client:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):return None
        async def get(self,url):return Response()
    with TestClient(app) as client:
        with patch('app.main.httpx.AsyncClient',return_value=Client()):
            data=client.get('/api/space-environment/power?latitude=0&longitude=0&start=2026-11-10&end=2026-11-10').json()
        invalid=client.get('/api/space-environment/power?start=2026-11-12&end=2026-11-10')
    assert data['status']=='verified'
    assert data['measurements']['ALLSKY_SFC_SW_DWN']['20261110']==4.2
    assert 'spacecraft cabin' in data['scope'].lower()
    assert invalid.status_code==422

def test_donki_cache_is_marked_cached_and_force_refreshes(tmp_path,monkeypatch):
    from unittest.mock import patch
    monkeypatch.setattr('app.main.SPACE_CACHE',tmp_path/'donki-cache.json')
    class Response:
        status_code=200
        headers={}
        def raise_for_status(self):return None
        def json(self):return [{'flrID':'flare-1','beginTime':'2026-11-13T10:00Z','classType':'C2.0'}]
    class Client:
        calls=0
        async def __aenter__(self):return self
        async def __aexit__(self,*args):return None
        async def get(self,url):
            self.calls+=1
            return Response()
    with TestClient(app) as client:
        with patch('app.main.httpx.AsyncClient',return_value=Client()):
            live=client.get('/api/space-weather?refresh=true').json()
        with patch('app.main.httpx.AsyncClient',side_effect=AssertionError('fresh cache should avoid a NASA request')):
            cached=client.get('/api/space-weather').json()
        with patch('app.main.httpx.AsyncClient',return_value=Client()):
            refreshed=client.get('/api/space-weather?refresh=true').json()
    assert live['status']=='verified'
    assert cached['status']=='cached'
    assert cached['retrieved_at']==live['retrieved_at']
    assert refreshed['status']=='verified'

def test_donki_retries_rate_limited_catalog_once(tmp_path,monkeypatch):
    from unittest.mock import patch
    monkeypatch.setattr('app.main.SPACE_CACHE',tmp_path/'donki-cache.json')
    class Response:
        headers={}
        def __init__(self,status,body):self.status_code=status;self.body=body
        def raise_for_status(self):
            if self.status_code>=400:
                import httpx
                raise httpx.HTTPStatusError('failed',request=httpx.Request('GET','https://api.nasa.gov'),response=httpx.Response(self.status_code))
        def json(self):return self.body
    class Client:
        def __init__(self):self.flare_calls=0
        async def __aenter__(self):return self
        async def __aexit__(self,*args):return None
        async def get(self,url):
            if '/FLR?' in url:
                self.flare_calls+=1
                if self.flare_calls==1:return Response(429,[])
                return Response(200,[{'flrID':'flare-retried','beginTime':'2026-11-13T10:00Z'}])
            return Response(200,[])
    instance=Client()
    with TestClient(app) as client:
        with patch('app.main.httpx.AsyncClient',return_value=instance):
            data=client.get('/api/space-weather?refresh=true').json()
    assert instance.flare_calls==2
    assert data['status']=='verified'
    assert any(event['event_id']=='flare-retried' for event in data['events'])

def test_power_cache_is_labeled_and_can_be_refreshed(tmp_path,monkeypatch):
    from unittest.mock import patch
    monkeypatch.setattr('app.main.ROOT',tmp_path)
    class Response:
        status_code=200
        headers={}
        def raise_for_status(self):return None
        def json(self):
            return {'parameters':{'ALLSKY_SFC_SW_DWN':{'units':'kW-hr/m^2/day'}},
                    'properties':{'parameter':{'ALLSKY_SFC_SW_DWN':{'20261110':4.2}}}}
    class Client:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):return None
        async def get(self,url):return Response()
    with TestClient(app) as client:
        with patch('app.main.httpx.AsyncClient',return_value=Client()):
            live=client.get('/api/space-environment/power?latitude=0&longitude=0&start=2026-11-10&end=2026-11-10&refresh=true').json()
        with patch('app.main.httpx.AsyncClient',side_effect=AssertionError('fresh cache should avoid a NASA request')):
            cached=client.get('/api/space-environment/power?latitude=0&longitude=0&start=2026-11-10&end=2026-11-10').json()
        with patch('app.main.httpx.AsyncClient',return_value=Client()):
            refreshed=client.get('/api/space-environment/power?latitude=0&longitude=0&start=2026-11-10&end=2026-11-10&refresh=true').json()
    assert live['status']=='verified'
    assert cached['status']=='cached'
    assert cached['retrieved_at']==live['retrieved_at']
    assert refreshed['status']=='verified'

def test_offline_sync_history_and_pdf_report():
    import uuid
    with TestClient(app) as client:
        event={'sync_id':f'test-sync-{uuid.uuid4()}','astronaut_id':'AST-042','synced_at':'2026-11-13T00:00:00Z','completed':2,'conflicts':0,'remaining':0}
        first=client.post('/api/offline/sync-events',json=event)
        replay=client.post('/api/offline/sync-events',json=event)
        report=client.get('/api/reports/AST-042.pdf')
    assert first.status_code==201 and first.json()['idempotent_replay'] is False
    assert replay.status_code==201 and replay.json()['idempotent_replay'] is True
    assert report.status_code==200
    assert report.headers['content-type']=='application/pdf'
    assert report.content.startswith(b'%PDF')

def test_idempotent_writes_and_conflicts():
    with TestClient(app) as client:
        reading={'astronaut_id':'AST-042','timestamp_utc':'2030-01-10T12:00:00Z','heart_rate_bpm':70,'source':'SIMULATED'}
        first=client.post('/api/health/readings',json=reading)
        assert first.status_code==201
        second=client.post('/api/health/readings',json=reading)
        assert second.status_code==201 and second.json()['idempotent_replay'] is True
        third=client.post('/api/health/readings',json={**reading,'heart_rate_bpm':90})
        assert third.status_code==409

def test_new_optional_measurements_validation():
    with TestClient(app) as client:
        reading={'astronaut_id':'AST-042','timestamp_utc':'2030-01-11T12:00:00Z','source':'SIMULATED','respiratory_rate_bpm':16,'temperature_celsius':36.6,'systolic_mm_hg':118,'diastolic_mm_hg':76}
        assert client.post('/api/health/readings',json=reading).status_code==201
        assert client.post('/api/health/readings',json={**reading,'temperature_celsius':90}).status_code==422
