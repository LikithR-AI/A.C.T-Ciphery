# API contract

Run the service with `uvicorn backend.app.main:app --reload`, then use the
OpenAPI document at `/docs`. Health is public at `GET /api/v1/health`.
Authentication uses the `POST /api/v1/auth/register` bootstrap account (only
when the backend database is empty) or `POST /api/v1/auth/login`; all evidence,
training, model, dataset, prediction, and report operations require a bearer
token. Training additionally requires `admin` or `researcher` role.

The legacy Flask UI remains on port 5000 and keeps its original routes. New
clients should target the FastAPI contract only.

The React dashboard is in `dashboard/A.C.T Ciphery Frontend`. Its development
Vite server proxies `/api` to `http://127.0.0.1:8001`, so backend login and
registered-model calls work without browser CORS configuration. Dashboard
sessions prefer backend JWT authentication; the original local demo accounts
remain available when the backend is unavailable. Evidence uploads are run
through the local explanatory analyzer and, for backend sessions, synchronized
to `/evidence/upload` and `/evidence/analyze`. The ML Model Lab sends
schema-correct feature vectors to the maintenance, fraud, anomaly and URL API
workflows.

The Ledger can validate the persisted custody chain with
`GET /api/v1/integrity/chain/validate`. The Report page can create a persisted
server-side report with `POST /api/v1/reports/generate` and download it through
the returned report ID. These adapters are additive; local manifest export and
browser-generated reports remain available in demo sessions.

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
