# Phase 0 Repository Audit

Date: 2026-12-03

## Baseline

- Repository root: `/home/likes/Downloads/ACT_Forensics`.
- Existing application: Flask (`app.py`) with legacy templates and static assets preserved in place.
- Python: 3.14.10. Python 3.12 was not available in the execution environment.
- Git: `.git/` exists as an empty directory, but it is not an initialized Git repository.
- Tests: no automated test suite was present.
- Migrations: no Alembic configuration or migration files were present.
- Dependency state: the declared Flask stack was not installed; `import app` failed because `werkzeug`/Flask were unavailable. SQLAlchemy was also unavailable.
- Static compilation: `python -m py_compile app.py database.py forensics.py integrity.py scanner.py run.py` passed.

## Existing data

`data/act_forensics.db` passed SQLite integrity and foreign-key checks. It contains:

| Table | Rows |
| --- | ---: |
| evidence | 2 |
| chain_of_custody | 2 |
| vulnerabilities | 5 |
| attack_path_edges | 4 |
| other application tables | 0 |

A non-destructive backup was created at `data/act_forensics.pre-migration-20261203.sqlite` before migration work.

The two evidence records contain Windows paths (`C:\\Users\\ASUS F17\\...`) that do not exist on this Linux host, while the corresponding files are present under `static/uploads/`. The migration must resolve these paths by safe basename/relative-path matching and must never delete the originals.

## Findings requiring remediation

1. Flask is monolithic and uses a hardcoded secret and debug mode.
2. No FastAPI application, API versioning, SQLAlchemy models, Alembic migrations, auth middleware, job persistence, or test suite exists.
3. Legacy evidence records use non-portable absolute Windows paths.
4. Chain validation skips independent validation of the genesis block and does not validate index continuity.
5. Threat graph edges store titles while nodes expose database IDs, creating an ID-mapping mismatch.
6. Website scanning uses `verify=False`, follows arbitrary linked URLs, and has no SSRF/private-network or response-size protections.
7. Website vulnerabilities are inserted repeatedly on each scan without deduplication.
8. Verification temporary files are removed only for `NOT_FOUND`, leaving successful/tampered verification files behind.
9. Dependency declarations are incomplete for the requested backend and have not been installed in this environment.
10. No dataset manifest/acquisition/verification workflows or independent ML module pipelines exist.

## Migration plan

1. Establish the FastAPI foundation, environment configuration, logging, package metadata, Git ignore rules, and tests while retaining the Flask UI as a legacy compatibility surface.
2. Add a separate SQLAlchemy/Alembic backend database so the current SQLite database remains untouched; provide an explicit, non-destructive legacy import/path-repair utility.
3. Implement authenticated, role-protected versioned APIs, safe filesystem storage, persistent local jobs, report generation, audit logging, and model/dataset registries.
4. Harden the legacy scanner and integrity/chain logic without removing existing forensic capabilities.
5. Add dataset manifests and safe acquisition/inspection/verification scripts; never claim gated downloads succeeded.
6. Add independent digital-evidence, predictive-maintenance, phishing, and fraud feature/training/inference modules. Training exits clearly when a required dataset is absent.
7. Add API, unit, security, and integration tests; run them with whatever compatible dependencies are available, documenting any environment limitations.
8. Document the architecture, API contracts, dataset access requirements, model limitations, and future dashboard boundary.

