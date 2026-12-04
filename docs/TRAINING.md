# Training workflows

Training is dataset-driven. Public, locally verified datasets are used for all
listed runs; no synthetic records are used for registration.

```bash
python -m ml.digital_evidence.training.train --data path/to/image_labels.csv
python -m ml.predictive_maintenance.training.train --data path/to/ai4i.csv
python -m ml.predictive_maintenance.training.train_metropt --data datasets/raw/predictive_maintenance/uci-metropt-3/MetroPT3\(AirCompressor\).csv
python -m ml.predictive_maintenance.training.train_rul --data path/to/cmapss-or-rul.csv
python -m ml.predictive_maintenance.training.train_lstm --data path/to/cmapss-directory
python -m ml.cybersecurity.training.train_url --data path/to/phishing.csv
python -m ml.cybersecurity.training.train_fraud --data path/to/fraud.csv
python -m ml.cybersecurity.training.train_anomaly --data path/to/fraud.csv --target Class
python -m ml.digital_evidence.training.train_cnn --data path/to/image_labels.csv
python scripts/datasets/validate_training_data.py
python scripts/training/register_models.py
```

Each classifier writes versioned Random Forest, XGBoost, and Logistic Regression candidate artifacts,
a selected best artifact,
feature schema, model-comparison metrics, confusion matrices, ROC/PR curves,
feature-importance reports, and a run manifest. Metrics include precision,
recall, F1, false-positive rate, confusion matrix, and ROC/PR AUC where labels
support them. Shared metrics are stored under `artifacts/metrics/`; feature
importance reports are under `artifacts/explainability/`.

Verified local models currently include:

- `maintenance_failure_best`: AI4I failure classification; Random Forest,
  XGBoost, and Logistic Regression candidates; XGBoost selected by PR-AUC/F1.
- `maintenance_anomaly`: AI4I sensor Isolation Forest, fit on an 80/20 holdout
  training partition and evaluated against the held-out publisher label; its
  score is not a calibrated failure probability.
- `phishing_url_best`: UCI Phishing Websites classification; Random Forest,
  XGBoost, and Logistic Regression candidates; duplicate rows are removed
  before splitting; XGBoost selected by PR-AUC/F1.
- `metropt_failure_best`: MetroPT-3 compressor failure-window classification;
  5-minute aggregate features, publisher-derived failure intervals, and a
  chronological holdout beginning 2020-07-01. Random Forest, XGBoost, and
  Logistic Regression are compared; Logistic Regression is selected by
  PR-AUC/F1. Because the positive class is very sparse, PR-AUC/ROC-AUC are
  more informative than default-threshold F1.
- `maintenance_rul_best`: NASA PCoE C-MAPSS FD001-FD004 RUL regression with
  engine-level splits and XGBoost selected by RMSE/R2. The trained LSTM is kept
  as an explicitly non-registerable research artifact because its short CPU run
  underperformed the classical baseline.
- `digital_evidence_best`: source-grouped MISD image-splicing baseline using
  handcrafted image features. The CNN experiment is retained but not
  registered because its validation performance was near chance.
- `transaction_fraud_best`: credit-card fraud classification using a
  chronological holdout with duplicate removal before splitting.
- `transaction_anomaly`: credit-card Isolation Forest anomaly detection using a
  chronological holdout and publisher labels only for evaluation.

Time-series RUL training splits by engine unit and generates targets from
standard C-MAPSS train files. The trainer compares Linear Regression, Random
Forest, and XGBoost when available and records the asymmetric NASA score. The optional LSTM trainer
uses the same engine-level split and writes a PyTorch checkpoint, but its
current artifact is marked non-registerable pending a stronger run.

The local MLflow adapter records a run when MLflow is installed and otherwise
records `not_installed` in the run manifest. SHAP is similarly optional.

Joblib and pickle-like artifacts must be treated as trusted local artifacts only;
the API never loads arbitrary paths supplied by a client.
