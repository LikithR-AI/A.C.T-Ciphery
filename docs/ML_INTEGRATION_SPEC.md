# A.C.T. Forensics — Formal ML Integration Specification

## 1. Purpose

This document converts the platform mind map into an implementable contract
between datasets, feature extraction, trained models, backend APIs, and the
React dashboard. It distinguishes machine-learning predictions from forensic
integrity controls and from deterministic user-interface heuristics.

The platform must not send a feature vector to a model unless that vector was
produced by the same feature contract used during training.

## 2. Canonical architecture

```text
Authorized raw dataset
        ↓
Dataset manifest + checksum + validation report
        ↓
Task-specific feature extractor
        ↓
Leakage-safe training and evaluation
        ↓
Artifact + feature schema + metrics + limitations
        ↓
Validated model registry
        ↓
FastAPI task endpoint
        ↓
Dashboard adapter and result presentation
```

There is no single universal model. Provenance, phishing/fraud, and predictive
maintenance are separate bounded contexts with separate datasets, labels,
features, models, validation rules, and API contracts.

## 3. Formal model-to-feature map

### 3.1 Digital evidence and provenance

| Capability | Correct input | Feature/model | Current implementation | Dashboard connection |
|---|---|---|---|---|
| File integrity | Original bytes | SHA-256 digest | Implemented; deterministic, not ML | Evidence Lab and Ledger |
| Custody history | Evidence ID, actor, action, hash | Hash-chain record | Implemented in backend | Backend custody API; local ledger remains available |
| Image manipulation classification | Image bytes | OpenCV/Pillow features: ELA, edge density, EXIF count, frequency energy, noise, texture, JPEG blockiness, dimensions | `digital_evidence_best`, Random Forest, MISD | Evidence upload synchronizes to `/evidence/upload` and `/evidence/analyze` |
| Image deep-learning experiment | Image pixels | PyTorch CNN | Trained on MISD, intentionally non-registerable because validation was near chance | Research artifact only |
| Video/audio/document review | File bytes and decoded media | Legacy forensic heuristics and modality-specific checks | Implemented in `forensics.py`; no registered video/audio/document ML model | Local Evidence Lab |

Integrity is not an AI prediction. SHA-256 and custody records prove whether
the registered bytes changed; the image model estimates manipulation risk. Both
results must remain separate in reports and UI labels.

Current authorized image data is MISD. CASIA and FaceForensics++ from the plan
are not present locally, so they must not be listed as training sources until
their license and checksums are recorded.

### 3.2 Phishing URL detection

| Capability | Correct input | Feature/model | Current implementation | Dashboard connection |
|---|---|---|---|---|
| Raw URL triage | URL string | Deterministic URL indicators: scheme, IP host, punycode, depth, tokens, length | Local explainable heuristic in `src/lib/bank.ts` | Phishing Scanner |
| Backend URL indicators | URL string | Parsed URL indicators only | FastAPI `/cybersecurity/analyze-url` | Phishing Scanner backend check |
| UCI phishing classifier | Original UCI engineered feature vector | Registered `phishing_url_best` XGBoost model | Implemented and validated | Phishing workflow with exact stored schema |

The current UCI model was trained on the published engineered columns such as
`having_IP_Address`, `URL_Length`, `SSLfinal_State`, and related fields. It was
not trained on the raw URL string. Therefore the raw URL scanner must not map
its local fields (`hostLength`, `hasHttps`, `subdomainDepth`, etc.) into the
UCI schema by name or position.

To make raw URL ML production-ready, acquire a raw-URL-labelled dataset such
as an authorized PhishTank/URLHaus release and train a separate model with an
explicit `raw_url_feature_schema`. Until then, the raw URL page is a heuristic
triage tool and the UCI model is an offline-vector research model.

### 3.3 Transaction fraud and anomaly detection

| Capability | Correct input | Feature/model | Current implementation | Dashboard connection |
|---|---|---|---|---|
| Credit-card fraud classification | `Time`, `V1`–`V28`, `Amount` | `transaction_fraud_best`, Random Forest | Implemented on chronological holdout | Backend fraud workflow |
| Credit-card anomaly detection | Same 30 numeric features | `transaction_anomaly`, Isolation Forest | Implemented; labels used only for evaluation | Backend fraud workflow |
| UPI/bank verification | Transaction ID, amount, beneficiary, bank status | Deterministic record matching | Local dashboard workflow | Bank Portal and UPI Verification |

The UPI transaction object is not equivalent to the credit-card dataset. A
transaction ID and beneficiary cannot be passed to the credit-card model. A
future bank-fraud model requires a separately labelled bank/UPI dataset and a
new feature schema. Until then, UPI verification remains deterministic and
the credit-card models remain available through schema-aware backend workflows.

### 3.4 Predictive maintenance

| Capability | Correct input | Feature/model | Current implementation | Dashboard connection |
|---|---|---|---|---|
| AI4I machine-failure classification | Air temperature, process temperature, rotational speed, torque, tool wear | `maintenance_failure_best`, XGBoost | Implemented and validated | Backend maintenance workflow |
| AI4I sensor anomaly detection | Same five sensor features | `maintenance_anomaly`, Isolation Forest | Implemented and validated | Backend maintenance workflow |
| MetroPT compressor failure | Five-minute sensor aggregates: mean, std, min, max | `metropt_failure_best`, Logistic Regression selected from RF/XGBoost/Logistic candidates | Implemented; chronological holdout | Backend maintenance workflow |
| C-MAPSS remaining useful life | Three settings and 21 sensors | `maintenance_rul_best`, XGBoost | Implemented; engine-level split | Backend RUL workflow |
| Sequence RUL experiment | C-MAPSS sensor sequences | `maintenance_rul_lstm`, PyTorch LSTM | Trained but non-registerable research artifact | Not exposed as production inference |

AI4I, MetroPT, and C-MAPSS feature spaces are incompatible. The dashboard
must select the model from its registry schema and never reuse an AI4I form for
C-MAPSS or MetroPT data.

## 4. Algorithm coverage versus the mind map

| Planned algorithm | Status | Formal decision |
|---|---|---|
| XGBoost | Implemented for phishing, fraud, AI4I, MetroPT, and RUL | Registered where data-backed and validated |
| Random Forest | Implemented as comparison/baseline for classification and image evidence | Registered when selected by task metric |
| Isolation Forest | Implemented for AI4I and credit-card anomaly detection | Anomaly score is not a calibrated probability |
| CNN | Implemented and trained for MISD | Preserved as non-registerable research artifact |
| LSTM | Implemented and trained for C-MAPSS | Preserved as non-registerable research artifact |
| SHAP | Optional tree explanation adapter | Used when installed; otherwise labelled global feature-importance fallback |
| Logistic Regression | Implemented as a candidate for every shared classification workflow | Candidate metrics are recorded in each run manifest; only the task-selected artifact is registered |
| Linear Regression | Implemented as a C-MAPSS RUL regression candidate | Candidate metrics are recorded; it is not used as an anomaly detector and was not selected for registration |

Candidate algorithms are evaluated within the task-specific feature contract.
They are not cross-wired between datasets, and candidate artifacts remain
unregistered unless their task-level selection rule chooses them.

## 5. Dashboard-to-backend contract

| Dashboard area | Backend contract | Source of truth |
|---|---|---|
| Backend API login | `POST /api/v1/auth/login` | FastAPI JWT session |
| Model status | `GET /api/v1/models` | Model registry database |
| Model metrics/version | `/api/v1/models/{model_id}/metrics` and `/versions` | Registry manifests and checksums |
| Evidence upload | `POST /api/v1/evidence/upload` | Backend storage, Evidence table, custody chain |
| Evidence ML analysis | `POST /api/v1/evidence/analyze` | Legacy forensic result plus registered image model |
| Raw URL indicators | `POST /api/v1/cybersecurity/analyze-url` | Parsed URL indicators; raw URL model unavailable without vector |
| Fraud/anomaly vector inference | `POST /api/v1/cybersecurity/predict-fraud` | Credit-card feature schema |
| Maintenance inference | `POST /api/v1/maintenance/predict` | AI4I or MetroPT schema |
| RUL inference | `POST /api/v1/maintenance/rul` | C-MAPSS schema |
| Custody-chain validation | `GET /api/v1/integrity/chain/validate` | Persisted backend custody events |
| Persisted report | `POST /api/v1/reports/generate`, `GET /api/v1/reports/{report_id}` | Backend evidence, model registry, and prediction records |
| UPI verification | `GET/POST /api/v1/bank/transactions`, `POST /api/v1/bank/verify` | Persistent backend transaction records; deterministic match, not ML |
| Website scanner | `POST /api/v1/website/scan` | SSRF-protected backend source review, with local pasted-source fallback |

The dashboard uses one backend-authenticated workspace login. Backend results
must display model ID, version, dataset, algorithm, limitations, and whether
the result is heuristic or model-based.

## 6. Platform stack reconciliation

The mind map describes a target stack. The current implementation differs in
several places:

| Plan | Current repository | Required production decision |
|---|---|---|
| React + Vite | Implemented | Keep |
| Tailwind CSS | Custom CSS design system | Keep current system or migrate deliberately; do not claim Tailwind currently |
| FastAPI | Implemented | Keep |
| Scikit-learn/XGBoost | Implemented | Keep |
| PyTorch | Installed for CNN/LSTM experiments | Keep optional and version-pin deployment runtime |
| PostgreSQL | SQLite local backend | PostgreSQL migration/deployment still required |
| Supabase Storage | Local filesystem storage | Choose Supabase or another object store before production |
| Vercel + Render | Not deployed in this workspace | Add deployment configuration and secrets management |

## 7. Required production acceptance criteria

1. Every registered model has a dataset ID/version, checksum, feature schema,
   split strategy, metrics, limitations, and artifact checksum.
2. Every dashboard prediction selects a model by task and validates the exact
   feature schema before calling the API.
3. Integrity status, heuristic analysis, and ML risk are displayed as separate
   result categories.
4. Raw URL, UPI, AI4I, MetroPT, C-MAPSS, credit-card, and image inputs cannot
   be silently interchanged.
5. Backend authentication is distinguishable from local demo authentication.
6. API integration tests cover login, model listing, evidence upload/analyze,
   fraud inference, maintenance inference, RUL inference, and report creation.
7. Frontend tests cover session reset, backend login, local fallback, upload
   synchronization failure, and model-schema validation.
8. CASIA/FaceForensics++, PhishTank, PostgreSQL, Supabase, and deployment
   claims are marked planned until authorized and verified in this repository.

## 8. Recommended implementation order

1. Keep schema-aware task workflows and backend evidence synchronisation.
2. Keep the Logistic Regression and Linear Regression comparison candidates
   reproducible in manifests and expose selected model metadata through the
   registry; do not register every candidate as a production model.
3. Decide whether raw URL classification or UCI offline-vector classification
   is the product requirement; do not merge their schemas.
4. Add a separate bank/UPI fraud dataset and model if the Bank Portal must use
   ML rather than deterministic verification.
5. Keep the implemented bank, website, integrity-chain, and report adapters
   aligned with their backend contracts.
6. Migrate SQLite/local storage to the planned PostgreSQL/object-storage
   deployment only after the local contracts and integration tests are stable.
