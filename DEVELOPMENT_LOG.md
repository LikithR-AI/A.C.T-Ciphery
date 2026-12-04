# Development Log

## 2026-12-03 — Phase 0: Repository audit

### Files created

- `PHASE0_AUDIT.md`
- `DEVELOPMENT_LOG.md`
- `data/act_forensics.pre-migration-20261203.sqlite` (database backup)

### Commands executed

- Repository file inventory with `rg --files`.
- Git status and repository inspection.
- Python/pip version and installed-package inspection.
- Python static compilation of all legacy modules.
- SQLite schema, row counts, integrity check, and foreign-key check.
- Frontend API-reference search.
- Legacy path existence checks.

### Baseline results

- Static compilation passed.
- SQLite integrity and foreign-key checks passed.
- Flask runtime import failed because declared dependencies were not installed.
- Git metadata was an empty `.git/` directory, not a repository.

### Decisions

- Preserve the Flask UI and legacy modules in their current locations.
- Use a separate backend SQLite file by default to avoid destructive changes to the legacy schema.
- Add explicit migration tooling for legacy data/path repair.
- Do not download or fabricate datasets/models during implementation.

### Remaining tasks

- Foundation and dependency configuration.
- Backend/API/database/security implementation.
- Dataset infrastructure and independent ML pipelines.
- Legacy hardening.
- Automated tests and documentation.

## 2026-12-03 — Phases 1–8: foundation, stabilization, data/ML infrastructure, and QA

### Files and systems added

- FastAPI application under `backend/app/` with `/api/v1/` routing, Pydantic schemas, RBAC, signed bearer tokens, audit logging, CORS, upload limits, rate limiting, reports, and persistent training jobs.
- SQLAlchemy models for users, evidence, integrity, custody, datasets, jobs, experiments, model registry/version records, predictions, alerts, reports, and audit logs.
- Alembic baseline in `migrations/` and `alembic.ini`; backend DB is separate from the preserved legacy DB.
- Safe local storage abstraction with path traversal protection and temporary-file cleanup.
- Dataset manifest and safe acquisition/inspection/verification scripts; gated sources remain manual.
- Independent ML packages for digital evidence, predictive maintenance (classification, anomaly detection, RUL), phishing URLs, and transaction fraud.
- Feature extraction, evaluation metrics, artifact metadata, training entry points, optional CNN scaffold, docs, Makefile, and dashboard boundary.
- Automated tests under `backend/tests/`.

### Legacy fixes applied

- Repaired both stored Windows evidence paths to portable relative paths after creating `data/act_forensics.pre-migration-20261203.sqlite`.
- Added genesis/index/hash validation to the legacy custody chain.
- Added vulnerability/weakness deduplication and mapped graph edge titles to node IDs for the existing graph UI.
- Replaced scanner TLS downgrade, added public-target/redirect/response-size protections, and restricted linked-resource fetching.
- Removed successful/tampered verification temp-file leakage.
- Removed hardcoded Flask secret and default debug mode.

### Commands and results

- `.venv/bin/pip install -r requirements.txt`: passed after network approval; stable FastAPI/HTTPX versions are pinned.
- `.venv/bin/alembic upgrade head`: passed against a validation SQLite database.
- `.venv/bin/ruff check backend ml scripts`: passed.
- `.venv/bin/python -m compileall -q backend ml scripts`: passed.
- `SECRET_KEY=... .venv/bin/pytest -q`: **10 passed**.
- Dataset inspection and verification: passed; all listed datasets correctly reported missing because none was acquired.
- FastAPI route contract inspection: 31 routes registered.
- Legacy Flask smoke test: `GET /` returned HTTP 200; repaired legacy custody chain validated successfully.
- Existing forensic image analysis smoke test: completed against a preserved upload using the legacy heuristic engine.
- Git initialization: completed after approval; no commit was created, so existing files remain reviewable as uncommitted work.

### Environment limitation

The host is Python 3.14.10 rather than the preferred Python 3.12. Its Starlette test client hangs even for a minimal FastAPI application in this execution environment, so API tests use route-contract and direct-service validation; the HTTPX dependency is installed and the documented runtime remains Uvicorn. A Python 3.12 CI run should be added before production deployment.

### Not completed / intentionally deferred

- No dataset was downloaded, because all manifest sources require manual, gated, or license-aware acquisition.
- No trained model, metric, or model version is claimed or fabricated.
- MLflow, XGBoost, SHAP, PyTorch, pandas, scikit-learn, and OpenCV remain optional until authorized datasets and the research environment are available; baseline code is present and fails clearly when inputs are absent.
- The dashboard UI remains intentionally out of scope; the existing Flask UI is preserved.

## 2026-12-04 — Verified ML baseline implementation

### Dataset acquisition and validation

- Acquired the public UCI AI4I 2020 dataset into `datasets/raw/predictive_maintenance/uci-ai4i-2020/`.
- Acquired the public UCI Phishing Websites dataset into `datasets/raw/cybersecurity/uci-phishing-websites/`.
- Recorded source URLs, download dates, archive names, and SHA-256 checksums in `acquisition.json`.
- `verify_datasets.py` confirmed both archive checksums.
- `validate_training_data.py` confirmed AI4I has 10,000 rows, no missing cells, no duplicate rows, and 339 failures; phishing has 11,055 rows, no missing cells, and 5,206 duplicate rows retained in raw form and documented.
- All CASIA, Columbia, FaceForensics++, DFDC, NASA, IMS, CWRU, PhishTank, URLhaus, credit-card, and IEEE-CIS sources remain absent because access is gated, manual, or not appropriate for automated acquisition.

### Dependencies and environment

- Installed CPU-capable Pandas 3.1.2, scikit-learn 1.9.1, XGBoost 3.4.1, Joblib 1.6.0, Matplotlib 3.11.2, and OpenCV 5.1.0.95 in `.venv`.
- `nvidia-smi` could not communicate with a driver; no CUDA training was attempted.
- PyTorch, SHAP, and MLflow were not installed because no legitimate image/C-MAPSS/fraud training run currently justifies their disk cost and the NVIDIA runtime is unavailable.

### Models trained and verified

- `maintenance_failure_best`: AI4I numeric sensor baseline. Random Forest and XGBoost candidates were trained on 8,000 rows and evaluated on 2,000 stratified holdout rows after excluding identifiers and direct failure-mode columns. XGBoost selected by PR-AUC/F1: precision 0.9000, recall 0.6618, F1 0.7627, ROC-AUC 0.9736, PR-AUC 0.8162, false-positive rate 0.0026.
- `maintenance_anomaly`: separate Isolation Forest on five sensor features. Its decision score is explicitly not a calibrated failure probability.
- `phishing_url_best`: UCI ARFF baseline after removing 5,206 duplicate rows before splitting. Random Forest and XGBoost candidates were trained on 4,679 rows and evaluated on 1,170 stratified holdout rows. XGBoost selected by PR-AUC/F1: precision 0.9523, recall 0.9523, F1 0.9523, ROC-AUC 0.9926, PR-AUC 0.9923, false-positive rate 0.0447. The raw duplicate count remains documented in the validation report.

### Integration

- Added registered model metadata, model versions, experiment records, training configuration, feature schemas, and artifact checksums to the backend database.
- Added safe cached model loading and actual maintenance failure/anomaly inference.
- Added phishing inference when a caller supplies the matching offline feature vector; raw URLs are not fetched automatically and cannot be treated as equivalent to the UCI engineered feature set.
- Reports now include registered model metadata and limitations.

### Remaining blockers

- No digital-evidence classifier was trained because CASIA/Columbia access was not available and the existing uploads are unlabeled.
- No transaction-fraud classifier was trained because the listed legitimate sources require separate access/terms.
- No RUL model was trained because C-MAPSS/N-CMAPSS were not acquired.
- CNN/LSTM training code exists but PyTorch was not installed or executed.

### Final verification for this phase

- `ruff check backend ml scripts`: passed.
- `python -m compileall -q backend ml scripts`: passed.
- `pytest -q`: **11 passed**; Python 3.14 emitted only dependency deprecation warnings.
- `alembic upgrade head`: passed through `0003_model_training_config`.
- Backend registry contains 3 validated model records and 3 experiment records.
- Registered maintenance classifier and Isolation Forest inference smoke tests passed.
- Dataset verification confirmed both acquired UCI archives; validation report was regenerated.
- Legacy Flask homepage returned HTTP 200; legacy chain validation and preserved image analysis passed.

## 2026-12-04 — MetroPT-3 acquisition and time-series baseline

### Dataset and provenance

- Acquired the authorized UCI MetroPT-3 archive into
  `datasets/raw/predictive_maintenance/uci-metropt-3/`.
- Recorded the official source, CC BY 4.0 license, download date, archive name,
  SHA-256, and publisher-derived label provenance in `acquisition.json` and
  `datasets/manifests/datasets.yaml`.
- Confirmed the archive checksum
  `aab991a970e58210de853bb8078ce0e63abb4d9412fdc5c79792dae3d8e1721a` and the
  extracted CSV checksum
  `db30ccb4ea402e3c8bf2c99db06e288d4f2a772f6928f9dbe26a920d69793e24`.
- The user-added AI4I and phishing folders were found to be byte-identical
  duplicates of the canonical raw files. They were retained for traceability;
  manifests and trainers use the canonical paths.

### Model and integration

- Added 5-minute MetroPT feature windows with mean, standard deviation, minimum,
  and maximum sensor aggregates in `ml/predictive_maintenance/data/metropt.py`.
- Derived labels only from the four failure intervals published by UCI; no
  labels were fabricated from model output or from a random split.
- Trained Random Forest and XGBoost candidates using a chronological holdout
  starting `2020-07-01`; XGBoost was selected by PR-AUC/F1.
- Registered `metropt_failure_best` version `1.0.0+6edcda0027e1` with artifact
  checksum verification. The maintenance endpoint accepts this model through
  `model_id` while preserving the existing AI4I default.
- The selected model has test ROC-AUC `0.9156` and PR-AUC `0.0731` on 17,904
  windows, including 55 positives. At the default 0.5 threshold it predicts no
  positives, so it is a ranking research baseline rather than a deployment-ready
  alarm model.

### Final checks

- `pytest -q`: **14 passed**.
- `ruff check backend ml scripts migrations`: passed.
- Python compilation: passed.
- Four validated registry models are present: AI4I failure, AI4I anomaly,
  MetroPT failure, and UCI phishing URL classification.

## 2026-12-04 — Complete feasible algorithm retraining

- Re-ran every currently feasible supervised candidate: Random Forest and
  XGBoost for AI4I failure, UCI phishing, and MetroPT failure.
- Reworked the AI4I Isolation Forest trainer to fit only on an 80/20 holdout
  training partition and report held-out anomaly metrics. The new registered
  version is `1.0.0+1d359d1ea638`.
- Candidate artifacts remain available beside each selected artifact, for
  example `maintenance_failure_random_forest.joblib`,
  `maintenance_failure_xgboost.joblib`, `metropt_failure_random_forest.joblib`,
  and `metropt_failure_xgboost.joblib`.
- No digital-evidence, CNN, LSTM/RUL, fraud-classification, or transaction
  anomaly model was trained because the required authorized labeled data and/or
  optional runtime is absent. No synthetic substitute was used.

## 2026-12-04 — Phase 4 implementation and validation

### Implemented

- Added a C-MAPSS-compatible RUL loader supporting standard train text files and labeled CSV input.
- Added engine-level RUL splitting, target generation, Random Forest/XGBoost comparison, MAE/RMSE/R2/NASA-score metadata, artifact manifests, and RUL API inference.
- Added RUL training-job routing without mixing it with failure classification.
- Extended digital-evidence features with OpenCV texture/quality, frequency, noise-residual, and JPEG-blockiness indicators.
- Added exact-duplicate rejection and source-aware image grouping to the traditional evidence pipeline.
- Reworked the optional CNN experiment to use source-aware groups, reproducible seeds, early stopping, checkpoints, and classification metrics.
- Added fraud temporal holdout support when a `Time` column is available and documented class-weighted imbalance handling without SMOTE.
- Added optional SHAP tree explanations with a labelled feature-importance fallback.
- Added optional local-file MLflow tracking that degrades explicitly when MLflow is not installed.
- Added model artifact SHA-256 registration and load-time verification.
- Added Python 3.12/3.14 CI and a PostgreSQL migration job definition.
- Added `docs/MODEL_EVALUATION.md` and `docs/DATASET_ACQUISITION.md`.

### Verification

- Alembic migration 0004 applied to the backend database.
- Clean SQLite migration from an empty database passed after making historical column migrations idempotent.
- Ruff passed.
- Python compilation passed.
- Pytest: 13 passed.
- RUL end-to-end contract smoke test passed with a temporary synthetic fixture; no synthetic model was registered.
- Image feature extraction smoke test passed against preserved evidence.
- Existing registered maintenance inference passed with artifact checksum verification and explanation fallback.
- Dataset inspection, verification, and training-data validation passed.

### Still blocked or intentionally unregistered

- CASIA/Columbia image data is not present under authorized local storage; no image model was trained or registered.
- NASA's official C-MAPSS portal currently marks the dataset unavailable; no RUL model was trained or registered.
- No authorized transaction-fraud dataset is present; no fraud model was trained or registered.
- PyTorch, SHAP, and MLflow are not installed in the current environment; optional experiments/adapters fail clearly or fall back.
- PostgreSQL CI is defined but has not run in this local environment.
- Python 3.12 CI is defined but the host runtime is Python 3.14.10.

## 2026-12-04 — Verified dataset expansion and complete feasible training

### Acquired and verified

- NASA PCoE C-MAPSS was acquired from the NASA-authored Zenodo distribution;
  the canonical archive is at
  `datasets/raw/predictive_maintenance/nasa-cmapss/CMAPSSData.zip`.
- Credit Card Fraud Detection was acquired from Zenodo record 7395559 at
  `datasets/raw/cybersecurity/credit-card-fraud/creditcard.csv`.
- MISD image-splicing data was acquired from Zenodo record 5525829 and cleaned
  into `datasets/manifests/misd_labels.csv` with source-aware grouping and
  exact-duplicate rejection.
- Acquisition metadata and SHA-256 checksums are recorded beside each dataset;
  partial transfer files were preserved with `.partial` suffixes and are not
  used by training.

### Training and registration

- Registered `maintenance_rul_best` version `1.0.0+f244fd39e645`; XGBoost
  achieved MAE `35.3418`, RMSE `49.3696`, R2 `0.6339`, and NASA score
  `5,633,022,178.24` on engine-level held-out units.
- Registered `digital_evidence_best` version `1.0.0+52c27c23f29c`; the
  source-grouped Random Forest baseline achieved F1 `0.8867` and ROC-AUC
  `0.9688`.
- Registered `transaction_fraud_best` version `1.0.0+aa064d9a4af4`; the
  chronological Random Forest holdout achieved F1 `0.8189` and ROC-AUC
  `0.9614`.
- Registered `transaction_anomaly` version `1.0.0+69f3d92214d6`; its held-out
  recall was `0.8000` with F1 `0.0543`, reflecting the expected alert-volume
  tradeoff of unsupervised detection.
- The MISD CNN and C-MAPSS LSTM were trained and preserved, but marked
  non-registerable because their current validation results were weak compared
  with the registered baselines. The final 20-epoch LSTM run achieved MAE
  `31.4589`, RMSE `48.2617`, R2 `0.5939`, and NASA score `183,523,994,756.21`;
  its NASA score and R2 remain below the registered XGBoost RUL model.

### Integration and workspace completion

- Fraud classification and anomaly inference are routed through the
  cybersecurity API; digital evidence uses the registered image baseline; RUL
  inference uses `maintenance_rul_best`.
- Added operational README files to previously empty project directories,
  including dataset staging, reports, logs, storage, configs, experiments, and
  test namespaces. The `dashboard` directory was intentionally left untouched
  per request.
- Dataset inspection, checksum verification, training-data validation, model
  registration, inference smoke tests, lint, compilation, and the full test
  suite were rerun after the changes.

## 2026-12-04 — Formal algorithm coverage and persistence adapters

### Algorithm coverage

- Added Logistic Regression as a standardized candidate to the shared
  classification trainer. It is evaluated with scaling, class weighting,
  precision/recall/F1, false-positive rate, ROC-AUC, PR-AUC, confusion matrix,
  feature coefficients, plots, and manifest metadata.
- Added Linear Regression to the engine-level C-MAPSS RUL comparison. Its
  MAE was `40.7787`, RMSE `53.3988`, R2 `0.5717`, and NASA score
  `30,752,868,042.39`; XGBoost remains selected with the lowest NASA score.
- Re-trained the feasible classification workflows. MetroPT now selects
  Logistic Regression by PR-AUC/F1, with precision `0.4706`, recall `0.2909`,
  F1 `0.3596`, ROC-AUC `0.5642`, PR-AUC `0.2473`, and FPR `0.0010` on the
  chronological test set. Other tasks retain their prior selected model
  because the new candidate did not win their task-specific holdout metric.
- Re-registered the selected artifacts. The updated MetroPT registry version
  is `1.0.0+dab20ca32d58`; all candidate artifacts remain beside their
  selected artifact and are described in the run manifests.

### Explanation and dashboard persistence

- Extended the explanation adapter to support Logistic Regression pipelines
  with labelled coefficient contributions while preserving SHAP/global
  feature-importance behavior for tree models.
- Added dashboard adapters for the existing backend contracts:
  authenticated custody-chain validation in the Ledger and server-side report
  generation/download in the Report page. Local-first workflows remain
  available and are not silently replaced.

