from app.ai_service import assemble_evidence, explain

BASE = {'heart_rate_bpm': 70}
RISK = {'status': 'WATCH', 'severity':'warning', 'reasons':[{'rule':'baseline_change','detail':'HR changed'}], 'action':'Verify reading'}
DATA = [{'timestamp_utc':'2026-11-02T10:00:00+00:00','heart_rate_bpm':92,'source':'SIMULATED','quality_status':'ok'}]

def test_evidence_is_from_readings_only():
    e = assemble_evidence(DATA,BASE,RISK)
    assert e['latest']['heart_rate_bpm'] == 92
    assert e['recent_window']['metrics']['heart_rate_bpm']['n_valid'] == 1
    assert e['verified_research_references'] == []

def test_missing_data_not_invented():
    e=assemble_evidence([],BASE,{'status':'NO_DATA','reasons':[],'action':'Collect data'})
    assert e['latest']['spo2_percent'] is None
    assert e['recent_window']['metrics']['spo2_percent']['mean'] is None
    assert 'No readings' in explain('summary',e)['answer']

def test_gemini_failure_falls_back(monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    monkeypatch.delenv('GEMINI_MODEL',raising=False)
    e=assemble_evidence(DATA,BASE,RISK)
    def broken(q, data):raise TimeoutError()
    r=explain('summary',e,generator=broken)
    assert r['mode']=='deterministic_offline_fallback'
    assert r['risk_status']=='WATCH'

def test_mock_cloud_cannot_override_risk_metadata():
    e=assemble_evidence(DATA,BASE,RISK)
    r=explain('why',e,generator=lambda q,x: 'These simulated readings merit review.')
    assert r['mode']=='mock_provider_explanation'
    assert r['risk_status']=='WATCH'
    assert r['simulated'] is True

def test_no_key_returns_fallback(monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    monkeypatch.delenv('GEMINI_MODEL',raising=False)
    r=explain('heart rate',assemble_evidence(DATA,BASE,RISK))
    assert r['mode']=='deterministic_offline_fallback'

def test_fallback_summarizes_cached_nasa_events_without_dose_inference():
    weather={'source':'NASA DONKI','status':'stale_cache','retrieved_at':'2026-11-12T10:00:00Z',
             'events':[{'event_type':'FLR','event_time':'2026-11-12T08:30:00Z','classification':'M1.2'}]}
    evidence=assemble_evidence(DATA,BASE,RISK,space_weather=weather)
    reply=explain('Summarize solar flare events',evidence)
    assert 'FLR at 2026-11-12T08:30:00Z' in reply['answer']
    assert 'not personal radiation-dose measurements' in reply['answer']
    assert 'NASA DONKI (stale_cache)' in reply['sources']

def test_fallback_reports_missing_measurements_and_quality():
    evidence=assemble_evidence(DATA,BASE,RISK)
    answer=explain('What data is missing and what is its quality?',evidence)['answer']
    assert 'quality flag: ok' in answer
    assert 'spo2_percent' in answer
    assert 'not reported' in answer
