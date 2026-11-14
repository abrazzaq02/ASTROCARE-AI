# Gemini integration — ASTROCARE AI

## What works

- `POST /api/ai/chat` builds a concise, server-sourced evidence packet from stored health readings, illustrative baselines and the existing deterministic risk engine.
- When both `GEMINI_API_KEY` and `GEMINI_MODEL` are configured, the backend calls Gemini using the official `google-genai` Python SDK.
- Without the cloud configuration, or if the provider fails, the endpoint returns a deterministic fallback and preserves monitoring.
- The browser displays which mode answered, the evidence source and the immutable rule-engine status.
- All seeded readings are fictional and SIMULATED. The Gemini assistant does not train a physiological ML model.

## Windows 11

From `E:\Astrocare-AI\backend`:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Set `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend/.env`, e.g. using a model currently available to your AI Studio account. **Do not send the key to anyone or paste it in ChatGPT.** The actual model is deliberately not hardcoded.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

In another terminal:

```powershell
cd E:\Astrocare-AI\frontend
npm install
npm run dev
```

Open `http://localhost:5173/ai`.

To test the API:

```powershell
$body = @{astronaut_id='AST-042';question='Why is my heart rate above baseline?'} | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:8000/api/ai/chat -Method Post -ContentType 'application/json' -Body $body
```

Run tests in backend folder with `.\.venv\Scripts\python.exe -m pytest -q`.

## Honest limitations

- No live NASA astronaut measurements are used for explanations; NASA OSDR catalog is research context only.
- LLM text is *not guaranteed* free of hallucinations; production use requires grounded output schemas, medical subject-matter review, robust output checks and authorized source retrieval.
- Cloud requests transmit the reduced fictional evidence and question to an external provider. Do not use real private health data until consent/privacy controls and legal terms have been reviewed.
- Firebase and production authorization are not completed; the local demo mode is not suitable for real medical data.
- Illustrative thresholds are not NASA-approved medical rules. Rule classifications are never overwritten by the LLM.
- No cloud API credentials are included. AI cloud mode cannot be verified without a key, so tests use mocks.
