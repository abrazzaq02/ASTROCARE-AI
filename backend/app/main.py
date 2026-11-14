"""ASTROCARE AI prototype API. All seeded measurements are SIMULATED.
No clinical decisions; thresholds are illustrative and configurable in code.
"""
import os, json, math, random, sqlite3, hashlib, logging, urllib.parse, asyncio, httpx
from io import BytesIO
from xml.sax.saxutils import escape
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException, Depends, Header, Query as APIQuery, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict, field_validator
from dotenv import load_dotenv
load_dotenv()

ROOT=Path(__file__).resolve().parents[2]
DB=Path(os.getenv('DATABASE_PATH',str(ROOT/'astrocare.sqlite3')))
if not DB.is_absolute(): DB=ROOT/DB
MODE=os.getenv('DATABASE_MODE','sqlite')
AUTH=os.getenv('AUTH_MODE','demo')
logging.basicConfig(level=logging.INFO)
app=FastAPI(title='ASTROCARE AI Prototype API',version='0.2.0',description='Research prototype. No medical validation. Sample telemetry is synthetic.')
configured_origins=os.getenv('FRONTEND_ORIGINS') or os.getenv('FRONTEND_ORIGIN') or ''
allowed_origins=[origin.strip().rstrip('/') for origin in configured_origins.split(',') if origin.strip()]
if os.getenv('ENVIRONMENT','development').lower()!='production':
    allowed_origins.extend(['http://localhost:5173','http://127.0.0.1:5173'])
allowed_origins=list(dict.fromkeys(allowed_origins))
app.add_middleware(CORSMiddleware,allow_origins=allowed_origins,allow_credentials=True,allow_methods=['GET','POST'],allow_headers=['Authorization','Content-Type'])

class Reading(BaseModel):
    model_config=ConfigDict(extra='forbid')
    astronaut_id:str=Field(min_length=3,max_length=60,pattern=r'^[A-Za-z0-9_-]+$')
    timestamp_utc:datetime
    heart_rate_bpm:float|None=Field(default=None,ge=20,le=250)
    spo2_percent:float|None=Field(default=None,ge=0,le=100)
    sleep_duration_hours:float|None=Field(default=None,ge=0,le=24)
    sleep_quality_score:float|None=Field(default=None,ge=0,le=100)
    stress_score:float|None=Field(default=None,ge=0,le=10)
    activity_steps:int|None=Field(default=None,ge=0,le=200000)
    activity_minutes:float|None=Field(default=None,ge=0,le=1440)
    source:Literal['SIMULATED','RESEARCH','SENSOR','MANUAL']='SIMULATED'
    dataset_id:str|None=None
    measurement_type:str='daily_summary'
    confidence:float|None=Field(default=None,ge=0,le=1)
    quality_status:Literal['ok','missing','suspect']='ok'
    respiratory_rate_bpm:float|None=Field(default=None,ge=0,le=90)
    temperature_celsius:float|None=Field(default=None,ge=20,le=45)
    systolic_mm_hg:float|None=Field(default=None,ge=40,le=280)
    diastolic_mm_hg:float|None=Field(default=None,ge=20,le=180)
    fatigue_score:float|None=Field(default=None,ge=0,le=10)
    mood_score:float|None=Field(default=None,ge=0,le=10)
    @field_validator('timestamp_utc')
    @classmethod
    def utc(cls,v):
        if v.tzinfo is None: raise ValueError('Timezone offset required')
        return v.astimezone(timezone.utc)

AST={'id':'AST-042','name':'Alex Morgan (fictional)','role':'Flight Engineer','mission':'ARES-07','vehicle':'Mars Transit Habitat','mission_start':'2026-09-19','mission_length_days':210,'data_source':'SIMULATED'}
BASE={'heart_rate_bpm':72,'spo2_percent':98,'sleep_duration_hours':7.5,'stress_score':3,'activity_minutes':45}
# DEMO ONLY. These are NOT NASA-approved or clinically established thresholds.
RULES={'hr_high':100,'spo2_low':94,'sleep_low':5,'stress_high':7,'activity_low':15,'stale_hours':48}

@contextmanager
def connection():
    c=sqlite3.connect(DB)
    c.row_factory=sqlite3.Row
    try: yield c; c.commit()
    finally: c.close()

def initialize():
    DB.parent.mkdir(parents=True,exist_ok=True)
    with connection() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS readings(id TEXT PRIMARY KEY,astronaut_id TEXT NOT NULL,timestamp_utc TEXT NOT NULL,payload TEXT NOT NULL);CREATE INDEX IF NOT EXISTS reading_astronaut_time ON readings(astronaut_id,timestamp_utc);CREATE TABLE IF NOT EXISTS alerts(id TEXT PRIMARY KEY, astronaut_id TEXT NOT NULL, payload TEXT NOT NULL, acknowledged INTEGER DEFAULT 0);CREATE TABLE IF NOT EXISTS sync_events(sync_id TEXT PRIMARY KEY,astronaut_id TEXT NOT NULL,synced_at TEXT NOT NULL,completed INTEGER NOT NULL,conflicts INTEGER NOT NULL,remaining INTEGER NOT NULL);CREATE INDEX IF NOT EXISTS sync_astronaut_time ON sync_events(astronaut_id,synced_at);''')
        count=c.execute('SELECT count(*) FROM readings').fetchone()[0]
        if count==0:
            rng=random.Random(1701); end=datetime(2026,11,2,8,tzinfo=timezone.utc)
            for i in range(90):
                t=end-timedelta(days=89-i)
                fatigue=i>=86
                r=Reading(astronaut_id=AST['id'],timestamp_utc=t,heart_rate_bpm=round(72+2*math.sin(i/5)+rng.uniform(-3,3)+(15 if fatigue else 0),1),spo2_percent=round(98+rng.uniform(-1,0.7)-(1.5 if fatigue else 0),1),sleep_duration_hours=round(max(3,7.5+rng.uniform(-1,1)-(2.8 if fatigue else 0)),1),sleep_quality_score=round(max(30,82+rng.uniform(-10,8)-(24 if fatigue else 0)),1),stress_score=round(min(10,3+rng.uniform(-1,1)+(4 if fatigue else 0)),1),activity_steps=max(0,int(6700+rng.uniform(-1900,1800)-(3800 if fatigue else 0))),activity_minutes=max(0,round(45+rng.uniform(-15,15)-(27 if fatigue else 0),1)),source='SIMULATED',dataset_id='ASTROCARE-DEMO-V1',confidence=1,measurement_type='daily_summary')
                d=r.model_dump(mode='json'); ident=hashlib.sha256((r.astronaut_id+d['timestamp_utc']).encode()).hexdigest()[:20];c.execute('INSERT INTO readings VALUES (?,?,?,?)',(ident,r.astronaut_id,d['timestamp_utc'],json.dumps(d)))

@app.on_event('startup')
def startup(): initialize()

def owner(authorization:str|None=Header(None)):
    if AUTH!='firebase':return AST['id']
    if not authorization or not authorization.startswith('Bearer '):raise HTTPException(401,'Firebase bearer token required')
    try:
        import firebase_admin
        from firebase_admin import auth,credentials
        if not firebase_admin._apps:firebase_admin.initialize_app()
        identity=auth.verify_id_token(authorization.split(' ',1)[1]);return identity['uid']
    except Exception:raise HTTPException(401,'Invalid Firebase token')

def ensure_access(astronaut_id,identity):
    if AUTH=='firebase' and astronaut_id!=identity:raise HTTPException(403,'Not authorized')
    if AUTH!='firebase' and astronaut_id!=AST['id']:raise HTTPException(404,'Unknown fictional astronaut')

def rows(aid):
    with connection() as c:return [json.loads(x['payload']) for x in c.execute('SELECT payload FROM readings WHERE astronaut_id=? ORDER BY timestamp_utc',(aid,)).fetchall()]

def analyze(reading:dict, history:list[dict]):
    reasons=[]
    if reading.get('quality_status')!='ok':reasons.append({'metric':'quality_status','rule':'reading_quality','detail':'Reading quality is not OK; verify it.'})
    values={'heart_rate_bpm':('hr_high','above'),'spo2_percent':('spo2_low','below'),'sleep_duration_hours':('sleep_low','below'),'stress_score':('stress_high','above'),'activity_minutes':('activity_low','below')}
    for metric,(rule,direction) in values.items():
        v=reading.get(metric)
        if v is None: continue
        threshold=RULES[rule]
        if (direction=='above' and v>threshold) or (direction=='below' and v<threshold): reasons.append({'metric':metric,'rule':rule,'observed':v,'illustrative_threshold':threshold,'detail':f'{metric} {v} is {direction} the illustrative demo threshold {threshold}.'})
        base=BASE.get(metric)
        if base is not None and metric in ['heart_rate_bpm','sleep_duration_hours'] and abs(v-base)>max(10 if metric=='heart_rate_bpm' else 2,0.2*base):reasons.append({'metric':metric,'rule':'baseline_change','observed':v,'baseline':base,'detail':f'{metric} differs from fictional baseline {base}.'})
    return {'status':'WATCH' if reasons else 'NORMAL','severity':'warning' if reasons else 'informational','reasons':reasons,'action':'Verify readings and follow mission medical procedures if changes persist.' if reasons else 'Continue routine monitoring.','disclaimer':'Demo rules are illustrative; not NASA medical guidance or diagnostic advice.'}

@app.get('/api/health')
def health():return {'status':'ok','service':'ASTROCARE AI','data_mode':'SIMULATED','auth_mode':AUTH,'database_mode':'sqlite' if MODE!='firestore' else 'firestore_requested_not_configured'}
@app.get('/api/astronauts')
def astronauts(identity=Depends(owner)):return [AST] if AUTH!='firebase' else [{'id':identity,'name':'Authenticated crew member','data_source':'USER'}]
@app.get('/api/astronauts/{astronaut_id}')
def astronaut(astronaut_id:str,identity=Depends(owner)):
    ensure_access(astronaut_id,identity);return AST if AUTH!='firebase' else {'id':identity,'name':'Authenticated crew member'}
@app.get('/api/health/readings/{astronaut_id}')
def readings(astronaut_id:str,limit:int=90,identity=Depends(owner)):
    ensure_access(astronaut_id,identity);return rows(astronaut_id)[-max(1,min(limit,1000)):]
@app.post('/api/health/readings',status_code=201)
def add_reading(reading:Reading,identity=Depends(owner)):
    ensure_access(reading.astronaut_id,identity)
    if AUTH!='firebase' and reading.source!='SIMULATED':raise HTTPException(400,'Demo mode accepts simulated records only')
    d=reading.model_dump(mode='json');key=hashlib.sha256((reading.astronaut_id+d['timestamp_utc']).encode()).hexdigest()[:20]
    with connection() as c:
        prior=c.execute('SELECT payload FROM readings WHERE id=?',(key,)).fetchone()
        if prior:
            previous=json.loads(prior['payload'])
            # Identical timestamp and content are a successful retry. Conflicts are never silently overwritten.
            if previous!=d: raise HTTPException(409,'A different record already exists at this timestamp; manual conflict resolution required')
            return {'id':key,'reading':previous,'risk':analyze(previous,[]),'idempotent_replay':True}
        c.execute('INSERT INTO readings VALUES (?,?,?,?)',(key,reading.astronaut_id,d['timestamp_utc'],json.dumps(d)))
    return {'id':key,'reading':d,'risk':analyze(d,[]),'idempotent_replay':False}
@app.get('/api/health/summary/{astronaut_id}')
def summary(astronaut_id:str,identity=Depends(owner)):
    ensure_access(astronaut_id,identity);data=rows(astronaut_id)
    if not data:return {'astronaut_id':astronaut_id,'latest':None,'risk':None,'count':0}
    now=data[-1];return {'astronaut_id':astronaut_id,'latest':now,'risk':analyze(now,data[:-1]),'count':len(data),'baseline':BASE,'provenance':'SIMULATED','last_7_days':data[-7:]}
@app.get('/api/health/trends/{astronaut_id}')
def trends(astronaut_id:str,identity=Depends(owner)):
    ensure_access(astronaut_id,identity);data=rows(astronaut_id);keys=['heart_rate_bpm','spo2_percent','sleep_duration_hours','stress_score','activity_minutes']
    return {'astronaut_id':astronaut_id,'window_days':7,'metrics':{k:{'mean':round(sum(v)/len(v),2) if (v:=[r[k] for r in data[-7:] if r.get(k) is not None]) else None,'count':len(v)} for k in keys},'source':'SIMULATED'}
@app.get('/api/alerts/{astronaut_id}')
def alerts(astronaut_id:str,identity=Depends(owner)):
    ensure_access(astronaut_id,identity);data=rows(astronaut_id)
    with connection() as c:acks={r['id']:bool(r['acknowledged']) for r in c.execute('SELECT id,acknowledged FROM alerts WHERE astronaut_id=?',(astronaut_id,))}
    items=[]
    for d in data:
        risk=analyze(d,[])
        if risk['reasons']:
            key=hashlib.sha256((astronaut_id+d['timestamp_utc']+'risk').encode()).hexdigest()[:20]
            items.append({'id':key,'astronaut_id':astronaut_id,'timestamp_utc':d['timestamp_utc'],'severity':risk['severity'],'title':'Demo health review','description':'; '.join(x['detail'] for x in risk['reasons']),'action':risk['action'],'acknowledged':acks.get(key,False),'source':'SIMULATED','reasons':risk['reasons']})
    with connection() as c:
        for a in items:c.execute('INSERT OR IGNORE INTO alerts VALUES (?,?,?,?)',(a['id'],astronaut_id,json.dumps(a),int(a['acknowledged'])))
    return items[-30:][::-1]
@app.post('/api/alerts/{alert_id}/acknowledge')
def acknowledge(alert_id:str,identity=Depends(owner)):
    with connection() as c:
        r=c.execute('SELECT astronaut_id FROM alerts WHERE id=?',(alert_id,)).fetchone()
        if not r:raise HTTPException(404,'Alert not found; retrieve alerts first')
        ensure_access(r['astronaut_id'],identity)
        c.execute('UPDATE alerts SET acknowledged=1 WHERE id=?',(alert_id,))
    return {'id':alert_id,'acknowledged':True}

class Query(BaseModel):
    astronaut_id:str='AST-042'
    question:str=Field(min_length=2,max_length=600)

@app.post('/api/ai/chat')
def chat(q:Query,identity=Depends(owner)):
    """Explain verified stored evidence; never trust frontend-submitted medical values."""
    ensure_access(q.astronaut_id, identity)
    from app.ai_service import assemble_evidence, explain
    data=rows(q.astronaut_id)
    risk=analyze(data[-1],data[:-1]) if data else {'status':'NO_DATA','severity':'informational','reasons':[],'action':'Collect valid readings.'}
    weather={'source':'NASA DONKI','status':'unavailable','retrieved_at':None,'events':[]}
    if SPACE_CACHE.exists():
        try:
            cached=normalize_donki_cache(json.loads(SPACE_CACHE.read_text(encoding='utf-8')))
            weather={key:cached.get(key) for key in ('source','status','retrieved_at','events')}
            weather['events']=(weather.get('events') or [])[-20:]
        except (OSError,ValueError) as exc:
            logging.warning('Could not load NASA cache for Copilot: %s',type(exc).__name__)
            weather['status']='unavailable'
    evidence=assemble_evidence(data, BASE, risk, space_weather=weather)
    return explain(q.question,evidence)

@app.post('/api/demo/reset')
def reset(identity=Depends(owner)):
    if AUTH!='demo':raise HTTPException(403,'Reset only in demo mode')
    with connection() as c:
        c.execute('DELETE FROM readings')
        c.execute('DELETE FROM alerts')
    initialize()
    return {'ok':True,'mode':'SIMULATED'}

class SyncEvent(BaseModel):
    sync_id:str=Field(min_length=8,max_length=80,pattern=r'^[A-Za-z0-9_-]+$')
    astronaut_id:str=Field(min_length=3,max_length=60,pattern=r'^[A-Za-z0-9_-]+$')
    synced_at:datetime
    completed:int=Field(ge=0,le=10000)
    conflicts:int=Field(ge=0,le=10000)
    remaining:int=Field(ge=0,le=10000)
    @field_validator('synced_at')
    @classmethod
    def sync_timestamp_timezone(cls,value):
        if value.tzinfo is None:raise ValueError('Timezone offset required')
        return value.astimezone(timezone.utc)

@app.post('/api/offline/sync-events',status_code=201)
def add_sync_event(event:SyncEvent,identity=Depends(owner)):
    ensure_access(event.astronaut_id,identity)
    payload=event.model_dump(mode='json')
    with connection() as c:
        prior=c.execute('SELECT sync_id FROM sync_events WHERE sync_id=?',(event.sync_id,)).fetchone()
        if prior:return {'sync_id':event.sync_id,'idempotent_replay':True}
        c.execute('INSERT INTO sync_events VALUES (?,?,?,?,?,?)',(
            event.sync_id,event.astronaut_id,payload['synced_at'],event.completed,event.conflicts,event.remaining
        ))
    return {'sync_id':event.sync_id,'idempotent_replay':False}

@app.get('/api/reports/{astronaut_id}.pdf')
def mission_report(astronaut_id:str,identity=Depends(owner)):
    ensure_access(astronaut_id,identity)
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph,SimpleDocTemplate,Spacer,Table,TableStyle

    data=rows(astronaut_id)
    latest=data[-1] if data else None
    recent=data[-7:]
    risk=analyze(latest,data[:-1]) if latest else {'reasons':[],'status':'NO_DATA'}
    metrics=('heart_rate_bpm','spo2_percent','sleep_duration_hours','stress_score','activity_minutes','respiratory_rate_bpm','temperature_celsius')
    labels={'heart_rate_bpm':'Heart rate (bpm)','spo2_percent':'SpO2 (%)','sleep_duration_hours':'Sleep (hours)','stress_score':'Stress (0-10)','activity_minutes':'Activity (minutes)','respiratory_rate_bpm':'Respiration (/min)','temperature_celsius':'Temperature (C)'}
    output=BytesIO()
    document=SimpleDocTemplate(output,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=16*mm,title='ASTROCARE Mission Summary')
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='ReportTitle',parent=styles['Title'],alignment=TA_CENTER,textColor=colors.HexColor('#0C2B62')))
    def paragraph(value,style='BodyText'):
        safe=str(value).encode('latin-1','replace').decode('latin-1')
        return Paragraph(escape(safe),styles[style])
    story=[
        paragraph('SITARAX ASTROCARE · MISSION HEALTH SUMMARY','ReportTitle'),
        paragraph('RESEARCH DEMONSTRATION · ALL CREW TELEMETRY IS SIMULATED','Heading2'),
        paragraph(f'Generated UTC: {datetime.now(timezone.utc).isoformat()}'),
        paragraph(f'Fictional astronaut: {astronaut_id} · Mission: ARES-07 · Records: {len(data)}'),
        paragraph(f'Latest sample: {latest.get("timestamp_utc","not available") if latest else "not available"} · Source: {latest.get("source","unavailable") if latest else "unavailable"}'),
        paragraph(f'Illustrative workflow status: {risk["status"]} · Not a medical assessment','Heading2'),
        Spacer(1,6),
        paragraph('Health trends · latest seven stored records','Heading2'),
    ]
    trend_rows=[[paragraph('Measurement','BodyText'),paragraph('Mean','BodyText'),paragraph('Valid / available','BodyText')]]
    for metric in metrics:
        values=[float(record[metric]) for record in recent if record.get(metric) is not None and record.get('quality_status')=='ok']
        trend_rows.append([paragraph(labels[metric]),paragraph(f'{sum(values)/len(values):.2f}' if values else 'No valid values'),paragraph(f'{len(values)} / {len(recent)}')])
    story.append(Table(trend_rows,colWidths=[75*mm,40*mm,45*mm],repeatRows=1,style=TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#DCEBFA')),
        ('GRID',(0,0),(-1,-1),0.35,colors.HexColor('#90A4BE')),
        ('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),6),
        ('RIGHTPADDING',(0,0),(-1,-1),6),
    ])))
    story.extend([Spacer(1,8),paragraph('Detected anomalies / reasons','Heading2')])
    reasons=risk.get('reasons',[])
    story.extend([paragraph(f'- {reason.get("detail","Review reason unavailable")}') for reason in reasons] or [paragraph('No illustrative rule reasons are present in the latest stored record.')])
    cached_events=[]
    cache_status='unavailable'
    if SPACE_CACHE.exists():
        try:
            nasa_cache=normalize_donki_cache(json.loads(SPACE_CACHE.read_text(encoding='utf-8')))
            cached_events=nasa_cache.get('events',[])
            cache_status=nasa_cache.get('status','unknown')
        except (OSError,ValueError) as exc:
            logging.warning('Could not include NASA cache in report: %s',type(exc).__name__)
            cache_status='unavailable'
    story.extend([Spacer(1,8),paragraph(f'NASA space-weather context · cached status: {cache_status}','Heading2')])
    if cached_events:
        for event in cached_events[-20:]:
            story.append(paragraph(f'{event.get("event_type","Event")} · {event.get("event_time","time not reported")} · {event.get("classification") or "classification not reported"} · {event.get("source_url","NASA DONKI")}'))
    else:
        story.append(paragraph('No cached NASA DONKI event records were available at report-generation time. DONKI does not provide personal radiation dose.'))
    story.extend([
        Spacer(1,8),
        paragraph('Data sources and scientific limitations','Heading2'),
        paragraph('Crew readings: SQLite demo records labeled SIMULATED; not NASA astronaut measurements. Space weather: NASA DONKI API catalog when available; context only, no crew dose. NASA POWER Earth-based environmental data are not habitat conditions or deep-space radiation dose. Research metadata: NASA OSDR/GeneLab and ground-based BIDMC, WESAD and Sleep-EDF references; participant measurement files are not included.'),
        paragraph('Risk thresholds are illustrative workflow rules, not clinical advice. This report does not diagnose, estimate radiation exposure, or establish that a crew member is safe.'),
        Spacer(1,8),
        paragraph('Offline synchronization history','Heading2'),
    ])
    with connection() as c:
        sync_rows=c.execute('SELECT synced_at,completed,conflicts,remaining FROM sync_events WHERE astronaut_id=? ORDER BY synced_at DESC LIMIT 50',(astronaut_id,)).fetchall()
    if sync_rows:
        for sync in sync_rows:
            story.append(paragraph(f'{sync["synced_at"]} · accepted {sync["completed"]} · conflicts {sync["conflicts"]} · remaining {sync["remaining"]}'))
    else:
        story.append(paragraph('No offline synchronization events have been recorded.'))
    document.build(story)
    return Response(content=output.getvalue(),media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename=astrocare-{astronaut_id}-mission-report.pdf'})

@app.get('/api/datasets')
def datasets():return json.loads((ROOT/'data'/'dataset_catalog.json').read_text(encoding='utf-8'))


@app.get('/api/research/catalog')
def research_catalog():
    """Research dataset provenance. This is metadata, NOT astronaut observations."""
    items=json.loads((ROOT/'data'/'dataset_catalog.json').read_text(encoding='utf-8'))
    return {'records':items,'count':len(items),'measurements_imported':0,'dashboard_data_origin':'SIMULATED','disclaimer':'No research participant values are represented as astronaut telemetry.'}

@app.get('/api/research/quality')
def research_quality():
    items=json.loads((ROOT/'data'/'dataset_catalog.json').read_text(encoding='utf-8'))
    return {'sources_cataloged':len(items),'research_measurements_imported':0,'verified_accessions':[x['accession'] for x in items if x.get('accession') and x.get('source_type')=='NASA_SPACEFLIGHT_RESEARCH'],'missing_validation':['Individual NASA study file manifests and assay units','Accession-specific redistribution terms','NASA scientific data preprocessing','Independent model evaluation on real participant data'],'status':'metadata_only'}

# Extended research analytics endpoints; existing routes are preserved.
from app.research.routes import router as advanced_router
app.include_router(advanced_router)


# NASA DONKI provides environmental context only; it does not report astronaut dosimetry.
SPACE_CACHE = ROOT / 'data' / 'space_weather_cache.json'
DONKI_TYPES = ('CME','FLR','GST','SEP','IPS')

def normalize_donki_cache(cached):
    """Upgrade the original flare-only cache to the current event schema."""
    if not isinstance(cached, dict):
        raise ValueError('NASA cache must be an object')

    events=[]
    for event in cached.get('events',[]):
        if not isinstance(event, dict):
            continue
        if event.get('event_type'):
            events.append(event)
        else:
            events.append(donki_event('FLR',{
                'flrID':event.get('flrID'),
                'beginTime':event.get('beginTime'),
                'peakTime':event.get('peakTime'),
                'endTime':event.get('endTime'),
                'classType':event.get('classType'),
                'sourceLocation':event.get('sourceLocation'),
            }))
    normalized=dict(cached)
    normalized.update(source='NASA DONKI',schema_version=2,events=events)
    return normalized

def donki_event(kind, item):
    """Keep DONKI's available event details and link back to its NASA catalog."""
    analyses=item.get('cmeAnalyses') or []
    analysis=analyses[-1] if analyses and isinstance(analyses[-1],dict) else {}
    endpoint=f'https://api.nasa.gov/DONKI/{kind}'
    description=item.get('note') or item.get('eventDescription') or analysis.get('note')
    return {
        'event_type':kind,
        'event_id':item.get('flrID') or item.get('activityID') or item.get('gstID') or item.get('sepID') or item.get('ipsID'),
        'event_time':item.get('beginTime') or item.get('startTime') or item.get('eventTime'),
        'peak_time':item.get('peakTime'),
        'end_time':item.get('endTime'),
        'classification':item.get('classType') or item.get('type') or item.get('catalog'),
        'description':description,
        'source_location':item.get('sourceLocation') or item.get('location'),
        'source_url':item.get('link') or endpoint,
        'catalog_url':endpoint,
    }

async def nasa_get_with_retry(client,url):
    """Make one bounded retry for transient NASA network or rate-limit failures."""
    for attempt in range(2):
        try:
            response=await client.get(url)
        except (httpx.TimeoutException,httpx.NetworkError):
            if attempt:
                raise
            await asyncio.sleep(.25)
            continue
        if response.status_code not in (429,500,502,503,504) or attempt:
            return response
        retry_after=response.headers.get('Retry-After')
        try:
            delay=max(.25,min(float(retry_after),2.0)) if retry_after else .5
        except ValueError:
            delay=.5
        await asyncio.sleep(delay)
    return response

async def fetch_donki(client,kind,start,end):
    """Fetch and validate one DONKI catalog without blocking the API event loop."""
    query=urllib.parse.urlencode({'startDate':start,'endDate':end,'api_key':os.getenv('NASA_API_KEY') or 'DEMO_KEY'})
    response=await nasa_get_with_retry(client,f'https://api.nasa.gov/DONKI/{kind}?{query}')
    response.raise_for_status()
    payload=response.json()
    if not isinstance(payload,list):
        raise ValueError(f'Unexpected NASA DONKI {kind} response')
    return [donki_event(kind,item) for item in payload if isinstance(item,dict)]

@app.get('/api/space-weather')
async def space_weather(refresh:bool=APIQuery(False)):
    """Return recent real NASA event context, preserving partial and stale states."""
    now=datetime.now(timezone.utc)
    start=(now-timedelta(days=7)).date().isoformat()
    end=now.date().isoformat()
    events=[]
    failures={}
    if SPACE_CACHE.exists() and not refresh:
        try:
            cached=normalize_donki_cache(json.loads(SPACE_CACHE.read_text(encoding='utf-8')))
            retrieved=datetime.fromisoformat(cached['retrieved_at'].replace('Z','+00:00'))
            if retrieved.tzinfo is not None and (now-retrieved.astimezone(timezone.utc)).total_seconds()<900:
                cached['status']='cached'
                cached['cache_note']='NASA response cache; no new live request was made.'
                return cached
        except (OSError,ValueError,KeyError,TypeError) as exc:
            logging.warning('Could not use NASA DONKI cache: %s',type(exc).__name__)
    timeout=httpx.Timeout(8.0,connect=3.0)
    try:
        async with httpx.AsyncClient(timeout=timeout,headers={'User-Agent':'ASTROCARE-ResearchPrototype/0.4'}) as client:
            results=await asyncio.gather(*(
                asyncio.wait_for(fetch_donki(client,kind,start,end),timeout=9.5)
                for kind in DONKI_TYPES
            ),return_exceptions=True)
        for kind,result in zip(DONKI_TYPES,results):
            if isinstance(result,Exception):
                failures[kind]=type(result).__name__
                logging.warning('NASA DONKI %s request failed: %s',kind,type(result).__name__)
            else:
                events.extend(result)
    except Exception as exc:
        logging.warning('NASA DONKI client unavailable: %s',type(exc).__name__)
        failures={kind:type(exc).__name__ for kind in DONKI_TYPES}
    if events or not failures:
        events.sort(key=lambda event:event.get('event_time') or '')
        result={
            'source':'NASA DONKI',
            'schema_version':2,
            'source_url':'https://api.nasa.gov/',
            'status':'partial' if failures else 'verified',
            'retrieved_at':now.isoformat(),
            'query_window':{'start_date':start,'end_date':end},
            'event_counts':{kind:sum(event['event_type']==kind for event in events) for kind in DONKI_TYPES},
            'failed_sources':failures,
            'events':events[-100:],
            'scope':'Space-weather event context only. NASA DONKI does not provide an astronaut personal radiation dose.',
        }
        try:
            SPACE_CACHE.parent.mkdir(parents=True,exist_ok=True)
            SPACE_CACHE.write_text(json.dumps(result),encoding='utf-8')
        except OSError as exc:
            logging.warning('Could not cache NASA DONKI response: %s',type(exc).__name__)
        return result
    if SPACE_CACHE.exists():
        try:
            cached=normalize_donki_cache(json.loads(SPACE_CACHE.read_text(encoding='utf-8')))
            cached['original_status']=cached.get('status')
            cached['status']='stale_cache'
            cached['failed_sources']=failures
            cached['error']='NASA feed unavailable; last successful retrieval shown, not live data.'
            return cached
        except (OSError,ValueError) as exc:
            logging.warning('Could not read NASA DONKI cache: %s',type(exc).__name__)
    return {'status':'unavailable','source':'NASA DONKI','retrieved_at':None,'events':[],'failed_sources':failures,'error':'NASA feed unavailable and no verified cache exists.','scope':'No spacecraft radiation dose is measured'}

@app.get('/api/space-environment/power')
async def nasa_power(
    latitude:float=APIQuery(0,ge=-90,le=90),
    longitude:float=APIQuery(0,ge=-180,le=180),
    start:date|None=None,
    end:date|None=None,
    refresh:bool=APIQuery(False),
):
    """Fetch a bounded NASA POWER Earth-point series; never reinterpret it as crew data."""
    today=date.today()
    start=start or today-timedelta(days=7)
    end=end or today-timedelta(days=1)
    if end<start or (end-start).days>31 or end>today:
        raise HTTPException(422,'Date range must be ordered, no more than 31 days, and not in the future')
    params={
        'parameters':'ALLSKY_SFC_SW_DWN,TOA_SW_DWN',
        'community':'RE',
        'longitude':longitude,
        'latitude':latitude,
        'start':start.strftime('%Y%m%d'),
        'end':end.strftime('%Y%m%d'),
        'format':'JSON',
    }
    query=urllib.parse.urlencode(params)
    url=f'https://power.larc.nasa.gov/api/temporal/daily/point?{query}'
    cache_key=hashlib.sha256(query.encode()).hexdigest()[:16]
    cache_path=ROOT/'data'/f'power_cache_{cache_key}.json'
    if cache_path.exists() and not refresh:
        try:
            cached=json.loads(cache_path.read_text(encoding='utf-8'))
            retrieved=datetime.fromisoformat(cached['retrieved_at'].replace('Z','+00:00'))
            if retrieved.tzinfo is not None and (datetime.now(timezone.utc)-retrieved.astimezone(timezone.utc)).total_seconds()<86400:
                cached['status']='cached'
                cached['cache_note']='NASA response cache; no new live request was made.'
                return cached
        except (OSError,ValueError,KeyError,TypeError) as cache_exc:
            logging.warning('Could not use NASA POWER cache: %s',type(cache_exc).__name__)
    try:
        timeout=httpx.Timeout(8.0,connect=3.0)
        async with httpx.AsyncClient(timeout=timeout,headers={'User-Agent':'ASTROCARE-ResearchPrototype/0.4'}) as client:
            response=await asyncio.wait_for(nasa_get_with_retry(client,url),timeout=9.5)
        response.raise_for_status()
        payload=response.json()
        properties=payload.get('properties') if isinstance(payload,dict) else None
        if not isinstance(properties,dict) or not isinstance(properties.get('parameter'),dict):
            raise ValueError('Unexpected NASA POWER response structure')
        result={
            'source':'NASA POWER',
            'source_url':url,
            'status':'verified',
            'retrieved_at':datetime.now(timezone.utc).isoformat(),
            'coordinates':{'latitude':latitude,'longitude':longitude},
            'period':{'start_date':start.isoformat(),'end_date':end.isoformat()},
            'units':payload.get('parameters',{}),
            'measurements':properties.get('parameter',{}),
            'scope':'Earth-based solar/environmental research data. Not a measurement of spacecraft cabin conditions or deep-space radiation dose.',
        }
        try:
            cache_path.parent.mkdir(parents=True,exist_ok=True)
            cache_path.write_text(json.dumps(result),encoding='utf-8')
        except OSError as cache_exc:
            logging.warning('Could not cache NASA POWER response: %s',type(cache_exc).__name__)
        return result
    except Exception as exc:
        logging.warning('NASA POWER request failed: %s',type(exc).__name__)
        if cache_path.exists():
            try:
                cached=json.loads(cache_path.read_text(encoding='utf-8'))
                cached['original_status']=cached.get('status')
                cached['status']='stale_cache'
                cached['error']='NASA POWER unavailable; showing a cached response for this query.'
                return cached
            except (OSError,ValueError) as cache_exc:
                logging.warning('Could not read NASA POWER cache: %s',type(cache_exc).__name__)
        return {'source':'NASA POWER','status':'unavailable','retrieved_at':None,'measurements':{},'error':'NASA POWER unavailable and no matching cached response exists.','scope':'No spacecraft habitat or personal radiation measurement is available.'}
