# A.C.T Ciphery dashboard

The active dashboard is the React/Vite application in
[`A.C.T Ciphery Frontend/`](<A.C.T Ciphery Frontend/>). The previous root
placeholder has been replaced with this project guide; the dashboard features
and page structure remain intact.

## Run locally

```bash
cd "dashboard/A.C.T Ciphery Frontend"
npm install
npm run dev
```

Open the URL printed by Vite, normally
`http://127.0.0.1:5173/`. If that port is already in use, Vite selects the
next available port.

For a production build and preview:

```bash
npm run typecheck
npm run build
npm run preview
```

## Included features

- Overview dashboard with cases, exhibits, threat posture and demo loading.
- Provenance AI evidence lab with image/media analysis, region review and
  integrity verification.
- Phishing URL, UPI payment and bank-transaction verification workflows.
- Admin-only bank portal and consumer-facing verification views.
- Threat globe, website source scanner and attack-path graph.
- SHA-256 integrity ledger, case history and printable report generation.
- Consumer/admin demo login and local case persistence through browser storage.
- Backend-connected ML Model Lab for registered maintenance, phishing, fraud and
  anomaly inference using stored feature schemas.

The frontend preserves its local demo workflows and also connects to the
validated FastAPI backend when a backend session is used. In development, Vite
proxies `/api` to `http://127.0.0.1:8001`, avoiding browser CORS issues. For a
deployed frontend, set `VITE_API_BASE_URL` to the public backend API prefix.

Backend credentials can be entered in either login form. If the backend is
unavailable, the original local demo accounts remain available:

```text
Consumer: consumer / consumer123
Admin: admin / admin123
```

## Validation

From the frontend directory:

```bash
npm run typecheck
npm run build
```

The dashboard does not remove or alter the backend's model registry, artifacts,
datasets, or legacy Flask UI.
