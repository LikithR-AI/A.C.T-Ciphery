# Model evaluation record

Only models backed by local, verified data are registered as validated.

## Current validated models

| Model | Dataset | Selection | Key holdout metrics |
|---|---|---|---|
| `maintenance_failure_best` | UCI AI4I 2020 | XGBoost by PR-AUC/F1 | Precision 0.9000; recall 0.6618; F1 0.7627; ROC-AUC 0.9736; PR-AUC 0.8162; FPR 0.0026 |
| `maintenance_anomaly` | UCI AI4I 2020 | Isolation Forest; fit on 8,000-row holdout-train partition | Precision 0.1063; recall 0.6885; F1 0.1842; ROC-AUC 0.8386; PR-AUC 0.1657; FPR 0.1821 |
| `phishing_url_best` | UCI Phishing Websites | XGBoost by PR-AUC/F1 | Precision 0.9523; recall 0.9523; F1 0.9523; ROC-AUC 0.9926; PR-AUC 0.9923; FPR 0.0447 |
| `metropt_failure_best` | UCI MetroPT-3 | Logistic Regression by PR-AUC/F1; chronological test from 2020-07-01 | Precision 0.4706; recall 0.2909; F1 0.3596; ROC-AUC 0.5642; PR-AUC 0.2473; FPR 0.0010; test positives 55 |
| `maintenance_rul_best` | NASA PCoE C-MAPSS FD001-FD004 | XGBoost by RMSE/R2 | MAE 35.3418; RMSE 49.3696; R2 0.6339; NASA score 5,633,022,178.24 |
| `digital_evidence_best` | MISD image splicing | Random Forest by F1 | Precision 0.9362; recall 0.8421; F1 0.8867; ROC-AUC 0.9688; PR-AUC 0.9604; FPR 0.0326 |
| `transaction_fraud_best` | Credit Card Fraud Detection | Random Forest by PR-AUC/F1; chronological holdout | Precision 0.9811; recall 0.7027; F1 0.8189; ROC-AUC 0.9614; PR-AUC 0.8185; FPR 0.0000176 |
| `transaction_anomaly` | Credit Card Fraud Detection | Isolation Forest; chronological holdout | Precision 0.0281; recall 0.8000; F1 0.0543; ROC-AUC 0.9501; PR-AUC 0.0404; FPR 0.0365 |

The original phishing data had duplicate rows; duplicates were removed before
the holdout split. MetroPT-3 is highly imbalanced: the selected Logistic
Regression classifier improves PR-AUC over the tree candidates but its default
threshold remains conservative, so threshold policy must be reviewed before
operational alerting. These metrics are dataset-specific research baselines and
do not establish deployment generalisation. Classification manifests retain
all three candidates (Random Forest, XGBoost, and Logistic Regression). The
C-MAPSS RUL manifest also retains Linear Regression alongside the tree
candidates; XGBoost remains registered because it has the lowest NASA score.

## Trained but intentionally unregistered

- `digital_evidence_cnn`: trained on source-grouped MISD images, but validation
  F1 was only 0.0184 and ROC-AUC 0.5239, so the traditional model remains the
  validated image baseline.
- `maintenance_rul_lstm`: trained for 20 CPU epochs on engine-grouped C-MAPSS
  sequences. It produced MAE 31.4589, RMSE 48.2617, R2 0.5939, and NASA score
  183,523,994,756.21. It is preserved for research comparison but remains
  unregistered because the classical baseline has stronger R2 and NASA score.

Registered classification and regression inference can request an explanation.
SHAP is used for compatible tree models when installed; Logistic Regression
uses labelled coefficient contributions, and other tree cases fall back to
clearly labelled global feature importance.
Feature importance is not causal evidence.
