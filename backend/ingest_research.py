"""Read catalog and optionally fetch tiny public metadata index; never bulk-download EDF files."""
import json,urllib.request
from pathlib import Path
root=Path(__file__).resolve().parents[1]
items=json.loads((root/'data'/'dataset_catalog.json').read_text())
print('Catalog entries:',len(items))
url='https://physionet.org/files/sleep-edfx/1.0.0/RECORDS'
try:
    req=urllib.request.Request(url,headers={'User-Agent':'AstrocareResearchPrototype/0.2'})
    with urllib.request.urlopen(req,timeout=12) as res:data=res.read(12000)
    (root/'data'/'sleep_edfx_RECORDS.txt').write_bytes(data)
    print('Saved published RECORDS index; no participant recordings downloaded.')
except Exception as exc:print('Network unavailable; catalog remains usable:',type(exc).__name__)
