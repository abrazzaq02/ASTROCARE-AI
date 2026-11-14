# ASTROCARE AI — Advanced research extension

## Implemented and verified
- Personal digital twin rolling median and robust MAD; configurable history window and minimum sample size.
- EWMA and CUSUM functions; not used as clinical alert authority.
- Quality-aware multimodal fusion: only readings with `quality_status=ok` are baseline candidates; uncertainty disclosed.
- SciPy experimental signal processing: PPG/ECG peak-rate estimation and missing-sample checks.
- Mission phase label and configurable baseline period; no invented environmental readings.
- Backend routes `GET /api/advanced/datasets` and `POST /api/advanced/analyze`.
- React Digital Twin page using existing API demo readings.
- BIDMC CSV, WESAD per-subject local pickle, and Sleep-EDF local hypnogram adapters.

## Research datasets: exact provenance and limitations

| Dataset | Location | Population | Integration status | Access notes |
|---|---|---|---|---|
| NASA OSDR | https://osdr.nasa.gov/bio/repo/search | Varies by study; research/omics | Study discovery catalog, no participant measurements downloaded | Review each accession and any restricted data |
| WESAD (UCI 465) | https://archive.ics.uci.edu/dataset/465/wesad%2Awearable%2Astress%2Aand%2Aaffect%2Adetection | 15 laboratory participants | Selected-subject local processing adapter; no files bundled | Original study's licensing and acknowledgment terms apply; not astronaut data |
| BIDMC PPG and Respiration Dataset 1.0.0 | https://physionet.org/content/bidmc/1.0.0/ | Hospital critical-care patients | Opt-in selected record download + CSV importer; no files bundled | 53 eight-minute recordings, waveforms 125 Hz and numerics 1 Hz; review PhysioNet licenses |
| Sleep-EDF Database 1.0.0 | https://physionet.org/content/sleep-edf/1.0.0/ | Ground-based sleep recordings | Local annotation-file importer; no files bundled | Original set is obsolete; expanded Sleep-EDF recommended for new studies |

NASA OSDR studies are scientific context, not direct simulation baselines. Do not pool subjects or environments when training. Ground-based studies do not establish performance on astronauts.

## Windows installation
From the unzipped project root:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install pyedflib   # optional EDF annotation reader
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe evaluate_demo.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Second PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173/digital-twin . API docs: http://localhost:8000/docs . Ensure `VITE_API_BASE_URL=http://localhost:8000` if set; the older pages use `VITE_API_URL=http://localhost:8000`.

### Dataset imports (optional, after reviewing licensing)

Run commands from `backend/`:

```powershell
.\.venv\Scripts\python.exe dataset_adapters\cli.py catalog
.\.venv\Scripts\python.exe dataset_adapters\cli.py download-bidmc --record 01 --allow-network
.\.venv\Scripts\python.exe dataset_adapters\cli.py process-bidmc ..\data\research_raw\bidmc_01_Numerics.csv
# Download only the permitted WESAD S2.pkl file yourself from original provider:
.\.venv\Scripts\python.exe dataset_adapters\cli.py process-wesad C:\datasets\S2.pkl --subject S2
# Obtain a Sleep-EDF EDF+ hypnogram file from PhysioNet:
.\.venv\Scripts\python.exe dataset_adapters\cli.py process-sleep C:\datasets\sleep\hypnogram.edf
```

WESAD per-subject pickle files should only be loaded from a trusted source because Python pickle is unsafe with untrusted files. No automatic large download is performed. Original files remain unchanged, hashes are recorded, and parsed outputs go under `data/research_processed/`.

### Example analysis request
```json
{"astronaut_id":"AST-042","mission_phase":"transit","baseline_window":28,"minimum_points":7,"readings":[{"timestamp_utc":"2026-11-02T08:00:00+00:00","quality_status":"ok","heart_rate_bpm":78,"source":"SIMULATED"}]}
```
This valid request returns `insufficient_data`; it does **not** invent a baseline from one reading.

## Missing or experimental
- Real participant recordings were **not downloaded** in the build environment (outbound networking unavailable).
- WESAD classifier training, macro F1, subject-independent evaluation: **not performed**.
- Signal peak-rate algorithm is experimental and not validated on a manually annotated dataset.
- Firebase Auth/Firestore not configured; demo mode uses SQLite. Do not deploy demo mode as a private health-record service.
- No cloud LLM RAG citations, live wearable sensors, or mission-approved medical escalation protocol.
- Frontend full compile/build in the build environment is not confirmed.
- No calibrated clinical thresholds or clinical validation.
- Resynchronization across phases is not inferred; the phase selector changes context labels, not simulated medical physics.
