# A.C.T Forensics

## Modular backend (current development path)

The project now contains a research-oriented FastAPI backend alongside the
preserved Flask UI. The backend is started with:

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env                   # set a real SECRET_KEY/password
uvicorn backend.app.main:app --reload
```

It serves `http://127.0.0.1:8000/api/v1/`; interactive API documentation is
available at `/docs`. The old Flask UI remains available with `python run.py`
on port 5000 and is deliberately not a dependency of the new dashboard.

The first account created with `POST /api/v1/auth/register` becomes the local
administrator; later sign-ups receive consumer access. The dashboard exposes
both registration and login through one backend-authenticated screen. Evidence uploads,
predictions, reports, datasets, and models require authentication; training
requires an administrator or researcher role.

Production deployment instructions for Vercel, the FastAPI service, PostgreSQL,
and Supabase Storage are in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

Install the optional research stack only when datasets are available:

```bash
pip install -r requirements-ml.txt
```

Dataset acquisition is metadata-first and respects registration/licensing
requirements. Inspect the manifest and place authorized data manually when
needed:

```bash
python scripts/datasets/inspect_datasets.py
python scripts/datasets/verify_datasets.py
python scripts/datasets/validate_training_data.py
python scripts/maintenance/migrate_legacy.py       # dry run
python scripts/maintenance/migrate_legacy.py --apply
pytest
```

The current workspace contains verified public UCI data for AI4I 2020 and UCI
Phishing Websites. Genuine local baselines are registered for maintenance
failure classification, maintenance anomaly detection, and phishing
classification. Their metrics, plots, feature schemas, and artifacts are under
`artifacts/`; use `python scripts/training/register_models.py` after a new
training run.

Phase 4 adds a C-MAPSS-compatible RUL trainer/inference endpoint, source-aware
digital-evidence feature/CNN experiments, transaction-fraud temporal/imbalance
handling, optional SHAP explanations, optional local MLflow tracking, artifact
checksums, and Python 3.12/PostgreSQL CI definitions. RUL, image, CNN, and
fraud models are not marked validated unless legitimate task data is present.

The current backend database is `data/act_forensics_backend.db`; the original
`data/act_forensics.db` is preserved and backed up before migration. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/API.md`](docs/API.md),
[`docs/TRAINING.md`](docs/TRAINING.md), and [`PHASE0_AUDIT.md`](PHASE0_AUDIT.md)
for scope, limitations, and migration details.

## Preserved Flask UI

**AI-Powered Digital Evidence & Threat-Link Analysis Platform**

A professional, single-machine forensic website modeled on industry tools like Identity Shield. Detects AI-fabricated media by inspecting **file source code for AI watermarks** (ChatGPT, Claude, Midjourney, DALL-E, etc.) and **camera EXIF signatures**, verifies file integrity (SHA-256), scans website source code for vulnerabilities, and maps attack paths — all in one platform.

No external database, no API keys, no heavy ML models. Runs offline on any machine.

---

## What it does

| Feature | How it works |
|---|---|
| **Evidence upload** | Attach images, video, audio, documents |
| **AI / fabricated detection** | Every file gets an **AI %** + verdict. Inspects file source code for AI watermarks and camera signatures |
| **Real vs AI accuracy** | Real camera photos (Canon, Sony, Apple, etc.) score **low AI %**; AI watermarks (OpenAI, Claude, Midjourney) score **high AI %** |
| **Pinpoint where AI is used** | Click any portion of an uploaded image → region-level AI % + verdict |
| **Source-code watermark scan** | Detects ChatGPT, Claude, Midjourney, DALL-E, Stable Diffusion, Firefly, Runway, Canva AI, Leonardo, Google Imagen, Meta Imagine |
| **SHA-256 integrity** | Re-upload a file → compare hash against stored record (VALID / TAMPERED / NOT_FOUND) |
| **Chain-of-custody ledger** | Tamper-evident log of every evidence action |
| **Website security scanner** | Paste a URL → deep source-code scan (HTML, JS, CSS) for exposed keys, weak auth, XSS, outdated libs, TLS |
| **Evidence Threat-Link Graph** | Interactive graph connecting vulnerabilities to evidence risks |
| **Attack-path prediction** | Predicts routes attackers could take to sensitive evidence |
| **Security fix recommendations** | Prioritised, CWE-mapped fixes for every weakness |
| **Final report** | One-click report combining evidence, integrity, weaknesses & attack paths |
| **Database** | Built-in SQLite (file-based) — nothing to configure |

---

## Quick start

### 1. Open the project folder
```powershell
cd "C:\Users\ASUS F17\Downloads\8 hr\ACT_Forensics"
```

### 2. Install requirements (one-time)
```powershell
python -m pip install -r requirements.txt
```

### 3. Run the website
```powershell
python run.py
```
or
```powershell
python app.py
```

A browser opens at **http://127.0.0.1:5000**.

### 4. Use it
- **Dashboard** — case stats + recent evidence
- **Evidence** — upload a file → see AI % + verdict → click image to check a *portion*
- **Integrity** — SHA-256 verify a file against a stored record
- **Website Scan** — paste a URL → deep source-code vulnerability scan
- **Threat Graph** — interactive attack-path / threat-link graph
- **Reports** — generate & download a final forensic report

---

## Project files

```
app.py                 # Flask backend (all routes + logic)
run.py                 # Launcher (opens browser)
database.py            # SQLite database layer
integrity.py           # SHA-256 hashing + chain-of-custody ledger
forensics.py           # AI detection engine (watermarks, EXIF, ELA, FFT, noise)
scanner.py             # Website source-code scanner + threat-link graph
requirements.txt       # Python packages
static/css/style.css   # Professional dark-theme styling (Identity Shield style)
templates/*.html       # Frontend pages
static/uploads/        # uploaded evidence (auto-created)
reports/               # generated reports (auto-created)
data/act_forensics.db  # SQLite database (auto-created)
```

---

## Notes for the demo

- **No internet required.** The website scanner attempts a live HTTP request; offline it reports that the target couldn't be reached.
- **AI % is a forensic risk estimate**, not courtroom proof. The UI states this clearly — transparency is a hackathon strength.
- **Demo data is seeded automatically** on first run, so the graph and reports show realistic data immediately.
- To reset everything, delete `data/act_forensics.db` and restart.

Good luck at the hackathon! 🚀
