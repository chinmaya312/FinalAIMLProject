# OFAC Payment Screening

OFAC Payment Screening is an end-to-end sanctions screening platform built for an MTech final project. It simulates a real banking workflow where outgoing payments are screened against OFAC watchlist data before processing.

The project combines:

- A Java backend for workflow orchestration and analyst case management
- A Python ML service for watchlist ingestion and hybrid ML-based name matching:
  a deterministic similarity baseline, a sentence-embedding similarity score
  (falls back to an offline character n-gram TF-IDF model when no internet
  access to the embedding model hub is available), and a logistic regression
  classifier trained on similarity + jurisdiction + amount features
- A React frontend for compliance analyst review and audit traceability

## Project Goals

1. Improve recall on real-world name variants (transliteration, word
   reordering, partial names) that break simple string-similarity thresholds,
   while controlling false positives better than a hand-tuned rule formula
2. Provide explainable screening output for analyst review
3. Maintain immutable audit history for compliance workflows
4. Offer reproducible evaluation metrics for academic submission

## Matching Methodology

Three approaches are implemented and compared (see `ml-service/evaluation/run_evaluation.py`):

1. **Baseline** - deterministic string-similarity threshold (`difflib.SequenceMatcher`)
2. **Rule-based Hybrid** - the original hand-tuned formula (similarity + jurisdiction + amount, fixed thresholds), kept for comparison
3. **ML Hybrid (proposed)** - sentence-embedding cosine similarity + a logistic
   regression classifier trained on labeled examples
   (`ml-service/data/training_cases.csv`), evaluated on a disjoint held-out
   set (`ml-service/evaluation/test_cases.csv`)

Run `python ml-service/data/generate_datasets.py` to (re)generate the
watchlist, training set, and evaluation set reproducibly (fixed random seed).
Run `python ml-service/evaluation/run_evaluation.py` to reproduce the
precision/recall/F1/false-positive-rate comparison across all three methods.

## Architecture

- backend: Spring Boot API and case workflow service
- ml-service: FastAPI watchlist matching and scoring engine
- frontend: React analyst dashboard
- infra: Docker Compose setup
- scripts: Local/docker start, preflight, and demo automation
- docs: Report template and architecture notes

## Prerequisites

- Java 17+
- Maven 3.9+
- Python 3.11+
- Node.js 20+
- Docker Desktop (for Docker run)
- Internet access for npm/pip installs and optional OFAC feed refresh

## Running Project Locally

### Quick Start (Recommended)

```bash
cd /path/to/OFAC-Payment-Screening
python scripts/preflight_check.py --mode local
python scripts/run_local.py
```

Optional flags:

- `python scripts/run_local.py --skip-install`
- `python scripts/run_local.py --skip-preflight`

### Manual Start

1. Start ML service:

```bash
cd ml-service
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001 --app-dir .
```

2. Start backend in another terminal:

```bash
cd backend
mvn spring-boot:run
```

3. Start frontend in another terminal:

```bash
cd frontend
npm install
npm start
```

4. Verify services:

```bash
curl http://localhost:8001/health
curl http://localhost:8080/api/health
```

Open http://localhost:3000.

## Run Project Using Docker

### Quick Start (Recommended)

```bash
cd /path/to/OFAC-Payment-Screening
python scripts/preflight_check.py --mode docker
python scripts/run_docker.py
```

Optional flags:

- `python scripts/run_docker.py --foreground`
- `python scripts/run_docker.py --skip-preflight`

### Manual Docker Commands

1. Start stack:

```bash
docker compose -f infra/docker-compose.yml up --build
```

2. Verify status:

```bash
docker compose -f infra/docker-compose.yml ps
curl http://localhost:8001/health
curl http://localhost:8080/api/health
```

3. Stop stack:

```bash
python scripts/stop_docker.py
```

Compose includes service health checks and starts services in healthy dependency order.

## Demo Run Scripts

After local or Docker stack is running:

```bash
cd /path/to/OFAC-Payment-Screening
python scripts/demo_run.py
```

The demo script executes:

1. Service readiness checks
2. Screening submission
3. Queue retrieval
4. Analyst decision submission
5. Audit trail retrieval

Optional parameters:

- `python scripts/demo_run.py --transaction-id TXN-VIVA-2001`
- `python scripts/demo_run.py --decision APPROVE`
- `python scripts/demo_run.py --analyst-user your.name`

## Evaluation Pipeline

Evaluation assets:

- Dataset: ml-service/evaluation/test_cases.csv
- Script: ml-service/evaluation/run_evaluation.py

Run evaluation:

```bash
cd ml-service
python evaluation/run_evaluation.py
```

Metrics generated:

- TP, FP, TN, FN
- Precision, Recall, F1
- Accuracy
- False Positive Rate
- Review Rate
- Baseline vs Hybrid delta

## Key APIs

ML service:

- GET /health
- GET /watchlist?limit=10
- POST /watchlist/refresh
- POST /screen

Backend:

- POST /api/screening
- GET /api/screening/cases
- GET /api/screening/cases?workflowStatus=PENDING_REVIEW
- POST /api/screening/cases/{transactionId}/decision
- GET /api/screening/cases/{transactionId}/audit

## Persistence Notes

- JPA entities backed by H2 for local profile
- Flyway migrations in backend/src/main/resources/db/migration
- PostgreSQL profile available via application-postgres.yml

## Troubleshooting

1. If `mvn` is missing, install Maven and add its `bin/` directory to PATH.
2. If `npm install` fails or times out, check proxy or network settings and retry.
3. If ports are already in use, change `BACKEND_PORT`, `ML_SERVICE_PORT`, or frontend `PORT`.
4. On corporate networks, configure pip proxy: `pip config set global.proxy http://your.proxy:port`
5. For Maven behind a proxy, add proxy settings to `~/.m2/settings.xml`.

## Scripts Reference

| Script | Description |
|---|---|
| `scripts/preflight_check.py` | Check prerequisites before startup |
| `scripts/run_local.py` | Start all services locally in separate terminals |
| `scripts/run_docker.py` | Start the stack with Docker Compose |
| `scripts/stop_docker.py` | Stop the Docker Compose stack |
| `scripts/demo_run.py` | Run the end-to-end demo screening flow |

All scripts require Python 3.11+ and use only the standard library (no extra dependencies).


## Final-submission enhancements
See `docs/FINAL_CHANGES.md` (synthetic-only watchlist by default, feature-level explanations, fail-safe fallback, tamper-evident audit chain, multi-seed evaluation with confidence intervals).

See also: `docs/ENHANCEMENT_PLAN.md` (model ladder, RAG case assistant), `docs/GLOSSARY_AND_DOMAIN.md`, `docs/END_TO_END_WALKTHROUGH.md`.
