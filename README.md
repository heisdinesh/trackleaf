# dev-web

Next.js (App Router, JS) app mirroring the `trackleaf` frontend setup:
`src/app`, `src/components`, `src/services` (axios `apiClient`), `src/config/envConfig.js`, `@/*` alias.

```bash
cp .env.example .env   # NEXT_PUBLIC_SERVER -> dev/service URL
npm install
npm run dev            # http://localhost:3001
```

- `/` shows backend + DB status from `dev/service` `GET /health/db`
- `/api/health` – the web app's own health route
