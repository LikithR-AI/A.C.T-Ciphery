# Dataset acquisition status

Dataset metadata is maintained in
[`datasets/manifests/datasets.yaml`](../datasets/manifests/datasets.yaml).
Raw datasets stay outside the database and are never fabricated by training
scripts.

## Verified locally

- UCI AI4I 2020 Predictive Maintenance: 10,000 rows, 0 missing cells, 339
  failure labels, archive checksum verified.
- UCI [MetroPT-3](https://archive.ics.uci.edu/dataset/791/metropt%203%20dataset):
  1,516,948 timestamped compressor readings, 15 sensor features, no missing
  cells, and the publisher's four failure intervals recorded in
  `datasets/raw/predictive_maintenance/uci-metropt-3/acquisition.json`.
- UCI Phishing Websites: 11,055 raw rows, 0 missing cells, 5,206 duplicate
  rows documented and removed before model splitting, archive checksum verified.
- NASA PCoE C-MAPSS: the NASA-authored Zenodo distribution was acquired and
  checksum verified at `datasets/raw/predictive_maintenance/nasa-cmapss/`;
  standard FD001-FD004 train/test/RUL files are present.
- Credit Card Fraud Detection: Zenodo record 7395559 was acquired and
  checksum verified at `datasets/raw/cybersecurity/credit-card-fraud/`; it has
  284,807 rows and 492 fraud labels.
- MISD image splicing: Zenodo record 5525829 was acquired and checksum verified
  at `datasets/raw/digital_evidence/misd/`; the cleaned source-grouped manifest
  contains 920 unique images (618 authentic, 302 spliced).

## Current blockers

- Columbia image-splicing data has download terms/form requirements.
- CASIA v2 access is not present in the workspace and mirrors require separate
  license/provenance review.
- IEEE-CIS fraud sources require authorized Kaggle access; the separate
  credit-card fraud run uses the authorized Zenodo release listed above.

Use the acquisition, inspection, verification, and validation scripts:

```bash
python scripts/datasets/download_datasets.py
python scripts/datasets/inspect_datasets.py
python scripts/datasets/verify_datasets.py
python scripts/datasets/validate_training_data.py
```

Manual data must be placed under the manifest's `raw_path`, with provenance and
checksums recorded in a local `acquisition.json`. Do not overwrite an existing
raw dataset without an explicit backup and review.
