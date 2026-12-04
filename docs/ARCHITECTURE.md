# A.C.T. Forensics architecture

The FastAPI service is versioned under `/api/v1/` and has four independently
trainable intelligence surfaces:

- Digital evidence: forensic signals, metadata, ELA/frequency features, and a
  separate research classification pipeline.
- Predictive maintenance: failure classification, anomaly detection, and RUL
  regression are distinct tasks with distinct labels and evaluation.
- Cybersecurity URL: URL/domain phishing analysis.
- Cybersecurity fraud: transaction fraud classification, kept separate from URL data.

The shared backend owns authentication, RBAC, audit logs, storage, evidence
integrity, chain of custody, job state, model/dataset registries, and reports.
Raw media and datasets stay on filesystem/object storage; database rows contain
metadata and hashes. The default backend SQLite file is
`data/act_forensics_backend.db`; the existing Flask database remains at
`data/act_forensics.db` until an explicit migration is reviewed.

The legacy Flask UI and modules remain in their original locations. They are
compatibility code, not the new ML API. Heuristic forensic output is labeled as
probabilistic and must not be presented as a definitive authenticity finding.

Model artifacts are loaded only from `artifacts/models`, are cached in-process,
and are checked against the SHA-256 stored in the model registry. RUL is a
separate regression task from failure classification and anomaly detection.
Phishing URL and transaction-fraud models have separate schemas and registry
IDs. The optional MLflow adapter is local-file based and does not replace the
application registry.
