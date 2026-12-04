# Dataset workspace

Raw and processed datasets are intentionally kept outside the database and are
ignored by Git. Three public UCI archives are currently present locally;
all other sources must be obtained manually under the module-specific folders
described by `datasets/manifests/datasets.yaml`. Run:

```bash
python scripts/datasets/inspect_datasets.py
python scripts/datasets/verify_datasets.py
```

The canonical local paths are `uci-ai4i-2020`, `uci-metropt-3`, and
`uci-phishing-websites`. The user-added `ai4i+2020+...` and
`phishing+websites` folders are retained as byte-identical duplicates for
traceability; they are not used by the training manifests.

The acquisition scripts never claim gated or registration-only datasets were
downloaded. Follow each manifest entry's official access instructions and
record the version/checksum in the manifest or a local metadata file.
