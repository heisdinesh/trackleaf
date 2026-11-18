# dev-service

Minimal Express + Prisma (PostgreSQL) service, MVC layout mirroring `trackleaf-service`.

```
config/       env + Prisma client (db.js)
routes/       URL -> controller mapping
controllers/  request/response handling
services/     business logic + DB access
middleware/   requestId, notFound
utils/        logger, customError, successHandler, errorCodes
prisma/       schema.prisma (+ migrations)
```

## Run

```bash
cp .env.example .env   # set DATABASE_URL
npm install            # also runs prisma generate
npm run dev            # http://localhost:8001
```

- `GET /health` – liveness (version, uptime)
- `GET /health/db` – readiness, runs `SELECT 1` through Prisma

Add models to `prisma/schema.prisma`, then `npm run db:migrate`.
