# dev-web

Next.js (App Router, JS) app mirroring the `trackleaf` frontend setup:
`src/app`, `src/components`, `src/services` (axios `apiClient`), `src/config/envConfig.js`, `@/*` alias.

```bash
cp .env.example .env   # NEXT_PUBLIC_SERVER -> dev/service URL
npm install
npm run dev            # http://localhost:3001
```

- `/` is the **mandi price forecast and selling advice** page. It calls the FastAPI service in `dev/forecast`
  (`NEXT_PUBLIC_FORECAST_API`, default `http://localhost:8010`; start it with
  `cd ../forecast && .venv/bin/uvicorn app.main:app --port 8010`). You can share a view with URL parameters, e.g.
  `/?crop=tomato&state=Karnataka&market=Kolar&date=2023-07-31&qty=10`.
- `/api/health` – the web app's own health route
