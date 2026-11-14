# ASTROCARE AI — NASA Mission Control theme

The original React routes, API calls, telemetry processing, and backend are preserved.

## Design tokens (exact user-selected colors)

| Token | Value |
|---|---|
| Background | `#07111F` |
| Cards | `#101E30` |
| Elevated | `#16263A` |
| Primary | `#22D3EE` |
| Secondary | `#3B82F6` |
| Success | `#22C55E` |
| Warning | `#F59E0B` |
| Critical | `#EF4444` |
| Primary text | `#F8FAFC` |
| Secondary text | `#94A3B8` |
| Border | `#26364A` |

Theme tokens are set in `frontend/src/style.css`. Recharts hardcoded colors in React source were also harmonized. Warning and danger remain distinct semantic colors. The existing prototype and its unfinished real-data integration remain unchanged.

## Windows

```powershell
cd E:\Astrocare-AI\frontend
npm install
npm run dev
```

The backend remains in `backend/`, with setup directions in README.md. There is no need to discard your existing environment files, database, or local data when applying this UI update.

## Verification

Frontend build could not be verified in the preparation runtime because npm dependency installation stalled. Verify with `npm run build` locally.
