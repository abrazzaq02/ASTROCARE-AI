# SITARAX ASTROCARE · Mission Control

This note supplements the root [README](../README.md). The project remains the original React 19 + TypeScript + Vite frontend and FastAPI + SQLite backend. The existing charting, Digital Twin, navigation and visual system were retained. This document does not promise NASA endorsement or medical validation.

## What is in the demo

| Page | What it demonstrates | Data boundary |
|---|---|---|
| `/` | Mission dashboard, vital indicators, alerts and trend charts | Persisted fictional demo readings from FastAPI/SQLite |
| `/digital-twin` | Personal rolling-baseline analysis and confidence/quality indicators | Fictional AST-042 readings; three extra example profiles are fictional |
| `/simulator` | Six selectable training scenarios, run/pause/reset and speed controls | Browser-memory simulation; no simulator records are written to SQLite |
| `/environment` | NASA DONKI event catalogs and NASA POWER daily Earth data | NASA event/environment records; not crew vitals, cabin conditions or personal radiation dose |
| `/ai` | Evidence-aware Copilot, optional Gemini and deterministic fallback | Server-stored demo evidence plus available cached DONKI metadata |
| `/research` | NASA and terrestrial-study metadata, populations and limitations | Catalog only; no research participant files are bundled |
| `/offline` | IndexedDB observation queue and server synchronization | Fictional local observations; browser storage is not encrypted |
| `/reports` | PDF health summary, cached NASA-event context and sync history | Stored demo records and available local cache only |

Original interface pages remain at `/classic`, `/classic-monitoring`, `/classic-history`, `/classic-alerts` and `/classic-profile`.

## NASA provenance and availability

- The backend queries NASA DONKI CME, FLR, GST, SEP and IPS endpoints concurrently with bounded HTTP timeouts. It returns event metadata and original NASA event links where available; each independently failing catalog is surfaced through `failed_sources`.
- A partial live response is not a full catalog. Recent verification reached NASA endpoints and returned CME event records while the FLR request returned an HTTP error. A cached event list is retained with a stale status and its original retrieval timestamp; it is not represented as a new live fetch.
- NASA POWER returned a live daily response with parameter names, units, query coordinates and timestamps. Its fill value (`-999`) is not converted into a real reading. The response is Earth-based solar/environmental context, not a spacecraft cabin or radiation-dose measurement.
- NASA OSDR/GeneLab references and BIDMC, WESAD and Sleep-EDF references are research discovery and provenance metadata. No participant-level values are injected into AST-042.

NASA source pages: [NASA APIs](https://api.nasa.gov/), [NASA POWER](https://power.larc.nasa.gov/), [OSDR](https://osdr.nasa.gov/), [GeneLab](https://genelab.nasa.gov/), [BIDMC](https://physionet.org/content/bidmc/1.0.0/), [WESAD](https://archive.ics.uci.edu/dataset/465/wesad+wearable+stress+and+affect+detection), [Sleep-EDF](https://physionet.org/content/sleep-edfx/1.0.0/), and [NASA Earthdata](https://www.earthdata.nasa.gov/).

## Reproduce verification on Windows

From `E:\ASTROCARE`:

```powershell
Set-Location E:\ASTROCARE\backend
..\.venv\Scripts\python.exe -m pytest -q

Set-Location E:\ASTROCARE\frontend
npm run build
```

The backend tests isolate writes using `backend\tests\conftest.py`; running them does not seed or alter the root demo database. The frontend build succeeds. Vite emits a chunk-size advisory because the existing application includes Three.js and charting dependencies.

## Latest verification

- Backend: **38 tests passed**. Three deprecation warnings remain from FastAPI's legacy startup hook and Starlette's HTTPX test-client integration.
- Frontend: the TypeScript/Vite production build passed. Vite reports a large-chunk advisory for the existing Three.js/chart bundle.
- Local services: the existing frontend at `http://127.0.0.1:5173/` and API health route at `http://127.0.0.1:8000/api/health` returned HTTP 200.
- NASA: a live NASA POWER query returned `verified` with measurement data. DONKI returned a `partial` result with 20 events; CME/GST/IPS/SEP succeeded and the FLR catalog returned HTTP 404. The UI/API preserve this partial status instead of presenting the missing catalog as live.
- Offline mode: browser network was switched offline, an explicitly simulated observation was queued in IndexedDB, then connection was restored and the backend accepted the queued observation. The temporary server-side test observation was removed afterward.
- Simulator: the elevated-heart-rate scenario displayed SIMULATED telemetry and an illustrative threshold explanation.
- Deployment guard: a Vercel production build without `VITE_API_URL` was rejected as intended.

`npm ci` could not remove a Windows native dependency while the already-running Vite process held it open (`EPERM`). The existing lockfile-based dependency tree still completed the production build. Retry `npm ci` after stopping the local frontend server on a clean checkout.

The workspace now has a local `main` Git branch with `.gitignore` exclusions verified for local environment files, the SQLite database, `.venv`, and `node_modules`. No remote is configured, no commit was created, and no live hosting deployment was performed. Deployment still requires the user's GitHub repository, Vercel/Render accounts, and configured production URLs/secrets.

## Safe demonstration flow

1. Start FastAPI and Vite using the root README instructions.
2. Visit `/`, confirm the backend status, timestamps and **SIMULATED** labels.
3. Use `/digital-twin` to show an individual baseline comparison and explain why uncertainty is not the same as “normal.”
4. Use `/simulator` to start *Elevated heart rate*, pause it, and identify which local rule was triggered. Switch to *Communications blackout* to show the held local sample.
5. Use `/environment` to distinguish current NASA DONKI records from stale/unavailable catalogs. Point out NASA POWER units and its Earth-only applicability.
6. Use `/research` to distinguish spaceflight study accessions from ground-based wearable and sleep datasets.
7. Optionally demonstrate the Copilot fallback, offline queue and PDF export.

Never describe a fictional scenario as NASA-observed, call NASA POWER a lunar-habitat sensor, describe DONKI as an astronaut dosimeter, or claim participant datasets trained a model.

## Deployment and privacy

The default `AUTH_MODE=demo` and local SQLite are for a fictional localhost demo only. Offline IndexedDB is not encrypted. Do not deploy this service publicly with writable demo endpoints or use real personal medical data. API keys stay in `backend\.env`; the shared NASA `DEMO_KEY` can be rate-limited. Gemini is optional and requires valid backend environment variables.
