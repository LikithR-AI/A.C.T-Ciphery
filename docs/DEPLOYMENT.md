# Production deployment

The repository is prepared as two connected deployments:

1. Vercel serves the React/Vite dashboard.
2. The FastAPI service runs as a persistent Python service and loads the
   validated ML artifacts. `render.yaml` and `Dockerfile` provide a Render
   deployment path, but the same container can run on another Docker host.
3. PostgreSQL stores users, evidence metadata, bank transactions, predictions,
   reports and audit records. Supabase Postgres is suitable; set its connection
   string as `DATABASE_URL`.
4. Supabase Storage keeps evidence and generated reports durable across backend
   redeploys. The service-role key must remain backend-only.

Vercel can also run FastAPI through its Python runtime, but this repository has
ML dependencies, model artifacts, network scanning and file analysis. Keeping
the API as a persistent service gives those operations a stable filesystem
cache, predictable process lifetime and a simpler deployment boundary. The
dashboard calls it through `VITE_API_BASE_URL`.

## Backend environment

Set these on the API service:

```text
APP_ENV=production
SECRET_KEY=<long-random-secret>
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require
ALLOWED_ORIGINS=https://<your-vercel-domain>
BOOTSTRAP_ADMIN_USERNAME=<admin-username>
BOOTSTRAP_ADMIN_PASSWORD=<12+-character-password>
SUPABASE_URL=https://<project>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<server-only-service-role-key>
SUPABASE_STORAGE_BUCKET=act-evidence
```

Create the private `act-evidence` bucket in Supabase Storage before the first
upload. Never expose `SUPABASE_SERVICE_ROLE_KEY` or `SECRET_KEY` in Vercel
frontend variables.

## Vercel setup

The root `vercel.json` already points Vercel at the nested dashboard. Import the
repository, then add this frontend environment variable:

```text
VITE_API_BASE_URL=https://<your-api-service>/api/v1
```

Deploy from the repository root. The Vercel build is equivalent to:

```bash
npm install --prefix "dashboard/A.C.T Ciphery Frontend"
npm run build --prefix "dashboard/A.C.T Ciphery Frontend"
```

After the Vercel domain is known, add it to the API service's `ALLOWED_ORIGINS`
and redeploy the API. This is required for browser requests across domains.

## Model artifacts

The deployment entrypoint runs Alembic migrations and registers only the
validated artifacts listed in `scripts/deploy/start_backend.sh`. The selected
artifacts are explicitly unignored in `.gitignore`; review them and commit them
before deployment. Large candidate artifacts and raw datasets remain excluded.

## First production check

```bash
curl https://<your-api-service>/api/v1/health
```

Then open the Vercel URL, create or use the configured administrator account,
upload one evidence file, run a phishing URL check, and generate a report. The
database should contain the user/evidence/prediction/report records, while the
file objects should appear in the private Supabase bucket.
