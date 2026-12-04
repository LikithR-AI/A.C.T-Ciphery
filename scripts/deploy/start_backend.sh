#!/bin/sh
set -eu

alembic upgrade head

# Register only the validated artifacts shipped with the deployment image.
python scripts/training/register_models.py \
  --manifest artifacts/models/cybersecurity/run_manifest_phishing_deployment.json \
  --manifest artifacts/models/cybersecurity/run_manifest.json \
  --manifest artifacts/models/cybersecurity/run_manifest_transaction_anomaly.json \
  --manifest artifacts/models/digital_evidence/run_manifest.json \
  --manifest artifacts/models/predictive_maintenance/run_manifest.json \
  --manifest artifacts/models/predictive_maintenance/run_manifest_anomaly.json \
  --manifest artifacts/models/predictive_maintenance/run_manifest_metropt.json \
  --manifest artifacts/models/predictive_maintenance/run_manifest_rul.json

exec uvicorn backend.app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
