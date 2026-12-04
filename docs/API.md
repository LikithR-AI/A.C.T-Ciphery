# API contract

Run the service with `uvicorn backend.app.main:app --reload`, then use the
OpenAPI document at `/docs`. Health is public at `GET /api/v1/health`.
Authentication uses `POST /api/v1/auth/register` for account creation and
`POST /api/v1/auth/login`; the first account is the local administrator and
later public sign-ups receive consumer access. All evidence,
training, model, dataset, prediction, and report operations require a bearer
token. Training additionally requires `admin` or `researcher` role.

The legacy Flask UI remains on port 5000 and keeps its original routes. New
clients should target the FastAPI contract only.

The React dashboard is in `dashboard/A.C.T Ciphery Frontend`. Its development
Vite server proxies `/api` to `http://127.0.0.1:8001`, so backend login and
registered-model calls work without browser CORS configuration. Dashboard
sessions use backend JWT authentication; there is no local demo-login bypass.
Evidence uploads are run
through the local explanatory analyzer and, for backend sessions, synchronized
to `/evidence/upload` and `/evidence/analyze`. Registered models are invoked
inside their task-specific workflows; the dashboard does not expose a separate
model administration page.

The Ledger can validate the persisted custody chain with
`GET /api/v1/integrity/chain/validate`. The Report page can create a persisted
server-side report with `POST /api/v1/reports/generate` and download it through
the returned report ID. These adapters are additive; local manifest export and
browser-generated reports remain available as a local export.

UPI verification uses the persistent backend bank contract: administrators
manage `/api/v1/bank/transactions`, investigators verify with
`POST /api/v1/bank/verify`, and suspicious records can be reported through the
transaction report endpoint. This is deterministic record verification, not a
fabricated UPI ML prediction; the credit-card fraud model is not compatible with
UPI transaction IDs or beneficiary fields.

Authenticated website scans use `POST /api/v1/website/scan`, which performs the
server-side SSRF-protected source review. The local pasted/saved-page path
remains available when a target cannot be fetched.

Registered model inference is available for maintenance failure classification
and maintenance anomaly detection when the local artifacts are present. The
RUL endpoint uses `maintenance_rul_best` when a validated C-MAPSS-compatible
artifact is registered. The phishing endpoint performs its model prediction
only when the request includes the offline feature vector matching the
registered UCI feature schema; it never fetches an untrusted URL automatically.
Fraud uses `transaction_fraud_best` when a validated fraud artifact is
registered and otherwise returns an explicit unavailable-model response.

Classification and RUL requests accept `explain: true`. Compatible tree models
return SHAP contributions when SHAP is installed, Logistic Regression returns
labelled coefficient contributions after scaling, and other tree cases use a
clearly labelled global feature-importance fallback. These explanations are
not causal evidence.
