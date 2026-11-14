"""Selective research dataset import. No datasets are treated as astronaut telemetry."""
from pathlib import Path
import csv, json, hashlib, urllib.request
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/'data'/'research_raw';PROCESSED=ROOT/'data'/'research_processed'
DATASETS={
 'bidmc':{'title':'BIDMC PPG and Respiration Dataset','url':'https://physionet.org/content/bidmc/1.0.0/','population':'Hospital patients in critical care','license':'PhysioNet open-access license; verify dataset page before redistribution','sample_file':'https://physionet.org/files/bidmc/1.0.0/bidmc_csv/bidmc_01_Numerics.csv','source_id':'bidmc/1.0.0','sensors':'PPG/ECG/respiration at 125 Hz; HR/RR/SpO2 numerics at 1 Hz'},
 'sleep_edf':{'title':'Sleep-EDF Database','url':'https://physionet.org/content/sleep-edf/1.0.0/','population':'Ground-based sleep research participants','license':'PhysioNet open-access license; verify requirements','sample_file':None,'source_id':'sleep-edf/1.0.0','sensors':'EDF polysomnography and expert sleep-stage hypnograms'},
 'wesad':{'title':'WESAD (Wearable Stress and Affect Detection)','url':'https://archive.ics.uci.edu/dataset/465/wesad%2Awearable%2Astress%2Aand%2Aaffect%2Adetection','population':'15 ground-based laboratory participants','license':'Original dataset site governs use; review acknowledgment policy','sample_file':None,'source_id':'UCI-465','sensors':'Chest ECG, EDA, EMG, respiration, temperature, accelerometer; wrist BVP/EDA/temperature/acceleration'},
 'nasa_osdr':{'title':'NASA Open Science Data Repository','url':'https://osdr.nasa.gov/bio/repo/search','population':'Study-specific spaceflight/analogue experiments','license':'Study-specific NASA metadata and file access controls','sample_file':None,'source_id':'OSDR','sensors':'Study-specific omics and other biology; not necessarily vital-sign telemetry'}
}

def sha256(file):
 h=hashlib.sha256()
 with open(file,'rb') as f:
  for chunk in iter(lambda:f.read(1<<16),b''):h.update(chunk)
 return h.hexdigest()

def download_bidmc_sample(record='01',allow_network=False):
 if not record.isdigit() or not 1<=int(record)<=53:raise ValueError('BIDMC record must be 01 to 53')
 if not allow_network:raise ValueError('Explicit --allow-network required; downloads are opt-in')
 RAW.mkdir(parents=True,exist_ok=True)
 result=[]
 for suffix in ('Numerics.csv','Signals.csv'):
  filename=f'bidmc_{int(record):02d}_{suffix}'
  url=f'https://physionet.org/files/bidmc/1.0.0/bidmc_csv/{filename}'
  target=RAW/filename
  with urllib.request.urlopen(url,timeout=30) as response,open(target,'wb') as f:
   import shutil
   shutil.copyfileobj(response,f)
  result.append({'file':str(target.relative_to(ROOT)),'sha256':sha256(target),'url':url})
 return result

def process_bidmc_numerics(path,output_dir=None):
 """Only selected ground-based BIDMC numerics. Preserve raw CSV unchanged."""
 path=Path(path); output_dir=Path(output_dir) if output_dir else PROCESSED
 output_dir.mkdir(parents=True,exist_ok=True)
 with path.open(newline='',encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
 if not rows:raise ValueError('Empty file')
 headers=list(rows[0]);lower={x.lower().replace(' ','').replace('(','').replace(')',''):x for x in headers}
 # Inspect field names; no fabricated mappings.
 parsed=[]
 for i,row in enumerate(rows):
  cleaned={k:(float(v) if v and _isfloat(v) else None) for k,v in row.items()}
  parsed.append({'sample_index':i,'numeric_fields':cleaned,'population':'ground_based_hospital','source':'BIDMC','measurement_type':'research','time_relative_to_recording':True})
 result={'dataset':'BIDMC','raw_sha256':sha256(path),'raw_path':str(path),'source_url':DATASETS['bidmc']['url'],'columns':headers,'n_rows':len(rows),'processing':['Parsed CSV numeric fields without assuming units','Preserved all missing values as null','Kept original file unchanged'],'records':parsed}
 out=output_dir/(path.stem+'_processed.json');out.write_text(json.dumps(result,indent=2),encoding='utf-8')
 return {'processed_file':str(out),'rows':len(rows),'raw_sha256':result['raw_sha256'],'columns':headers}

def _isfloat(s):
 try:float(s);return True
 except (ValueError,TypeError):return False

def process_wesad_subject(pickle_path,subject_id):
 """Process only one explicitly provided subject pickle. Requires locally obtained authorized WESAD files."""
 import pickle
 import numpy as np
 p=Path(pickle_path)
 if p.name!=f'{subject_id}.pkl':raise ValueError('Subject ID must match input filename')
 # WESAD original data can be large; do not import into astronaut records.
 with p.open('rb') as f:source=pickle.load(f,encoding='latin1')
 if str(source.get('subject'))!=subject_id:raise ValueError('Subject mismatch')
 labels=np.asarray(source.get('label',[])); counts={str(int(k)):int(v) for k,v in zip(*np.unique(labels,return_counts=True))}
 result={'dataset':'WESAD','subject':subject_id,'raw_sha256':sha256(p),'labels':counts,'source_url':DATASETS['wesad']['url'],'population':'laboratory_non_astronaut','sensor_names':{dev:list(parts) for dev,parts in source.get('signal',{}).items()},'note':'No training performed. Use subject-independent splits for future studies.'}
 PROCESSED.mkdir(parents=True,exist_ok=True);out=PROCESSED/f'wesad_{subject_id}_metadata.json';out.write_text(json.dumps(result,indent=2))
 return result

def process_sleep_edf_annotation(edf_path):
 """Read locally provided EDF+ hypnogram annotations without loading long-duration raw EEG."""
 import wfdb
 p=Path(edf_path)
 try:
  import pyedflib
 except ImportError as e:raise RuntimeError('Install optional pyedflib to read EDF annotation files') from e
 with pyedflib.EdfReader(str(p)) as reader:
  onset,duration,label=reader.readAnnotations()
 events=[{'start_seconds':float(o),'duration_seconds':float(d),'annotation':str(l)} for o,d,l in zip(onset,duration,label)]
 result={'dataset':'Sleep-EDF','population':'ground_based_sleep_study','raw_sha256':sha256(p),'annotation_count':len(events),'events':events,'source_url':DATASETS['sleep_edf']['url']}
 PROCESSED.mkdir(parents=True,exist_ok=True);out=PROCESSED/(p.stem+'_annotations.json');out.write_text(json.dumps(result,indent=2))
 return {'events':len(events),'file':str(out)}
