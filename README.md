# ASTROCARE-AI — SITARAX ASTROCARE · Mission Control

ASTROCARE AI Project

**A crew-health research prototype for missions beyond Earth orbit.** SITARAX brings fictional crew telemetry, explainable trend checks, NASA space-weather context and a hands-on mission simulator into one existing React + FastAPI application.

**Project created:** November 15, 2026.

> **Important:** This is a hackathon demonstration, not NASA software, medical advice, a validated clinical tool, or a radiation dosimeter. Every crew member and vital sign shown by this demo is fictional and labeled **SIMULATED**. NASA environmental data and research references are shown separately, with their limitations.

## What makes the demo useful

- **A connected mission console:** the dashboard, alerts, health history and Copilot use the same local FastAPI/SQLite records. The original fixture-based pages remain available under `/classic` routes.
- **A personal Digital Twin:** robust median/MAD comparisons use an astronaut’s own recent, quality-checked demo observations. Missing or sparse data are reported as uncertain instead of being called healthy.
- **Real NASA context, clearly bounded:** the backend requests NASA DONKI event catalogs and NASA POWER daily environmental parameters. These are mission-context sources, not astronaut measurements.
- **A scenario-driven simulator:** run, pause, reset or change speed across six training scenarios. Simulator values stay in the browser and are never uploaded as crew telemetry.
- **A useful research library:** NASA OSDR/GeneLab and ground-based BIDMC, WESAD and Sleep-EDF references include population, access and use limitations. No participant recordings are bundled or passed off as astronaut telemetry.
- **A resilient demo:** deterministic Copilot fallback, explicit stale/unavailable states, an IndexedDB offline queue, duplicate-safe synchronization and a provenance-aware PDF report.

## Launch on Windows

Prerequisites: Python 3.11 or newer and Node.js 20.19+ (or 22.12+).

From PowerShell in the project folder (adjust `E:\ASTROCARE` if needed):

```powershell
# One-time backend setup
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }

# Terminal 1: API
Set-Location E:\ASTROCARE\backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2: web app
Set-Location E:\ASTROCARE\frontend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm ci
npm run dev
```

Open the app at <http://127.0.0.1:5173/> and API documentation at <http://127.0.0.1:8000/docs>. After installing dependencies, `RUN_WINDOWS.bat` can launch both services.

`backend\.env` accepts an optional `NASA_API_KEY` (without it, NASA’s shared `DEMO_KEY` may be rate-limited). Gemini is optional: configure both `GEMINI_API_KEY` and `GEMINI_MODEL` in the backend environment. **Never put API secrets in the frontend.**

## GitHub and deployment

1. Create a GitHub repository and push the project files. `.gitignore` excludes local `.env` files, virtual environments, databases and generated build output. Commit `backend\.env.example` and `frontend\.env.example`, never the corresponding `.env` files or service credentials.
2. Deploy the API on Render: connect the repository, select **Blueprint** deployment so it reads `render.yaml`, and set `FRONTEND_ORIGINS` to the exact deployed frontend origin (for example `https://your-project.vercel.app`, without a trailing slash). Set `NASA_API_KEY` and the paired Gemini values in Render only when you have them; both integrations are optional. Wait for `GET /api/health` to pass.
3. The Render blueprint configures SQLite at `/var/data/astrocare.sqlite3` on a persistent disk. Use a Render plan that supports persistent disks and retain that disk to preserve demo records and API caches. SQLite and demo authentication are for a judging prototype, not a multi-user clinical service.
4. Deploy `frontend` on Vercel with **Root Directory** `frontend`, framework **Vite**, build command `npm run build`, and output directory `dist`. Set `VITE_API_URL` to the deployed API base URL (for example `https://your-api.onrender.com`), without a path suffix. The production build intentionally fails if this variable is missing. Redeploy after setting it.
5. Add the final Vercel origin to Render's `FRONTEND_ORIGINS` and redeploy/restart the API. Production CORS uses only configured origins; local Vite origins are added only in development. Verify the Vercel page loads and its dashboard receives `GET /api/health` successfully.

The GitHub Actions workflow runs backend tests and the frontend production build on pushes and pull requests. The Vercel SPA rewrite is retained for client-side routes. `AUTH_MODE=demo` is only a fictional demonstration mode, not user authentication; never submit real personal health data.

## NASA data in this project

### NASA DONKI

`GET /api/space-weather` requests CME, FLR, GST, SEP and IPS records from the NASA DONKI API, with bounded timeouts, concurrent requests, a local response cache, partial-feed reporting and source links. Event time, available classification and other available catalog details are preserved. A source may be unavailable or rate-limited; the API labels the result `partial`, `stale_cache` or `unavailable` rather than inventing events.

**DONKI does not report an astronaut’s personal radiation dose.** A solar event is environmental context, not a dose measurement or a prediction of crew health.

### NASA POWER

`GET /api/space-environment/power` queries daily `ALLSKY_SFC_SW_DWN` and `TOA_SW_DWN` values for a bounded date range and Earth location. Responses include units, coordinates, period, NASA source and retrieval timestamp. NASA POWER is **Earth-based environmental data**; it is not a measurement of a habitat, spacecraft shielding, or deep-space radiation. NASA fill values remain missing data.

### Research provenance

| Resource | What it contributes here | Boundary |
|---|---|---|
| [NASA DONKI](https://api.nasa.gov/) | Solar/heliophysics event context | Not an individual dose or health record |
| [NASA POWER](https://power.larc.nasa.gov/) | Earth-based solar/environmental parameters | Not spacecraft cabin or deep-space exposure |
| [NASA OSDR](https://osdr.nasa.gov/) and [GeneLab](https://genelab.nasa.gov/) | Spaceflight biological-research discovery and accession references | Study-specific; not a continuous vital-sign feed |
| [BIDMC PPG and Respiration](https://physionet.org/content/bidmc/1.0.0/) | Ground-based signal-processing research | Clinical terrestrial recordings; not astronauts |
| [WESAD](https://archive.ics.uci.edu/dataset/465/wesad+wearable+stress+and+affect+detection) | Ground-based wearable/stress algorithm experiments | 15-person laboratory study; not astronaut data |
| [Sleep-EDF](https://physionet.org/content/sleep-edfx/1.0.0/) | Ground-based sleep-signal research | Not astronaut telemetry |
| [NASA Earthdata](https://www.earthdata.nasa.gov/) | Earth-observation discovery | Product- and collection-specific; not habitat monitoring |

The [dataset catalog](data/dataset_catalog.json) records source links, populations, licensing/access caveats and intended use. The project includes **zero** third-party research-participant recordings; no terrestrial research values enter the demo astronaut record. Check each repository’s current citation, access and reuse rules before downloading or redistributing data.

## Digital Twin and Copilot

The Digital Twin page compares AST-042’s simulated history with a rolling personal baseline and reports data quality, sample count and uncertainty. Three additional crew profiles are fictional comparison examples, not population norms. The robust deviation method is a research prototype; its confidence display is not a calibrated probability.

The Mission Copilot summarizes stored evidence and available cached NASA event context. Without valid Gemini settings, a deterministic local response is used. When Gemini is configured, its explanation does not replace the rule-engine status. Neither mode diagnoses, prescribes, certifies a crew member as safe, or derives dose from solar events.

## Mission Simulator

Open `/simulator` and choose:

1. Normal lunar mission
2. Elevated heart rate
3. Sleep deprivation
4. Solar event during transit
5. Communication blackout
6. Lunar habitat environmental anomaly

Choose a speed, then **Start**, **Pause** or **Reset**. The page labels generated values **SIMULATED**, shows why local illustrative rules respond and keeps samples in browser memory. The solar scenario is a fictional training event; use `/environment` to see actual NASA catalog records.

## Suggested judging walkthrough (about 3 minutes)

1. **Start at `/`:** show the connected mission overview, timestamped demo health records and clearly visible SIMULATED provenance.
2. **Open `/digital-twin`:** choose a metric and baseline window. Explain that missing measurements remain missing and comparison profiles are fictional.
3. **Open `/simulator`:** select *Elevated heart rate*, run briefly, then pause. Point to the measurement responsible for the illustrative review and the Copilot dry-run explanation. Switch to *Communications blackout* to show held local telemetry.
4. **Open `/environment`:** show NASA DONKI status, retrieval time, event source link and any missing catalogs. Show NASA POWER units and its Earth-only scope. State explicitly: **neither source provides personal crew dose**.
5. **Open `/research`:** contrast actual spaceflight research accessions with ground-based BIDMC, WESAD and Sleep-EDF.
6. **Optional:** ask `/ai` to summarize a trend or event, demonstrate fallback without a key, then export `/reports`. The report records whether NASA events were cached and includes any recorded offline sync history.

**Short pitch:** “SITARAX does not pretend a solar-flare catalog is a radiation badge. It keeps crew-health simulations, NASA’s real environmental context and terrestrial research evidence distinct—then lets a mission team rehearse how an explainable monitoring workflow responds.”

## Tests and checks

```powershell
Set-Location E:\ASTROCARE\backend
..\.venv\Scripts\python.exe -m pytest -q

Set-Location E:\ASTROCARE\frontend
npm run build
```

The backend tests use `backend\tests\conftest.py` to isolate test writes from the preserved project SQLite database. The frontend build succeeds; Vite reports a bundle-size advisory from the existing Three.js/chart application.

To try PWA/offline behavior, visit once online using the production preview, then switch the browser’s network to **Offline**. Open `/offline`, queue an explicitly simulated observation, restore connectivity and choose **Synchronize**. Confirm that the queue clears only after server acceptance. Browser IndexedDB is not encrypted.

## API map

- `GET /api/health`, `/api/astronauts`, `/api/health/readings/{id}`, `/api/health/summary/{id}`, `/api/health/trends/{id}`, `/api/alerts/{id}`
- `GET /api/space-weather`, `/api/space-environment/power`
- `GET /api/research/catalog`, `/api/research/quality`, `/api/datasets`
- `POST /api/advanced/analyze`, `/api/ai/chat`, `/api/offline/sync-events`, `/api/health/readings`
- `GET /api/reports/{id}.pdf`

## Honest limitations

- Demo crew profiles, telemetry and simulator signals are fictional. There is no live astronaut sensor or verified flight-health stream.
- NASA DONKI may be rate-limited and individual event catalogs can fail independently. Cached records remain marked with their original retrieval time and stale status.
- NASA POWER is an Earth-based data product; the selected parameters are not spacecraft environmental readings or radiation dosimetry.
- Research resources are catalog metadata only; no NASA, PhysioNet or UCI participant data were downloaded, processed, or used to train the demo.
- Rule thresholds and baseline analysis are not medically validated or NASA-approved. The 3D anatomy view is illustrative.
- Local demo authentication and SQLite are not appropriate for deployment with real medical data. Offline records are unencrypted.
- Optional Gemini operation requires the user’s own valid credentials and has not been represented as an always-available feature.
