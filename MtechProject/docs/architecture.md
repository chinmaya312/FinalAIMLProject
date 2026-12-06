OFAC Payment Screening - architecture notes.

## End-to-end flow

1. Payment request enters the backend API (Spring Boot).
2. Backend calls the ML service (`POST /screen`) with sender/receiver names,
   countries, and amount.
3. ML service scores the receiver name against every watchlist entry
   (primary name + aliases) using two independent signals:
   - **Baseline**: `difflib.SequenceMatcher` ratio (contiguous-sequence match)
   - **Embedding**: cosine similarity in vector space (sentence-transformers
     `all-MiniLM-L6-v2` when available; falls back to an offline character
     n-gram TF-IDF vector space model otherwise -- see
     `ml-service/app/services/embedding_backend.py`)
4. The two similarity scores, a jurisdiction-risk flag, and a high-amount
   flag are combined into a 4-dimensional feature vector
   (`ml-service/app/services/features.py`) and passed to a logistic
   regression classifier (`ml-service/app/services/classifier.py`) trained
   on labeled examples. The classifier's predicted probability is the
   `riskScore` returned to the backend.
5. Decision thresholds map probability -> status: `REVIEW` (>= 0.70),
   `ESCALATE` (>= 0.40), `CLEAR` (below 0.40).
6. ML service returns match candidates, risk score, baseline/embedding
   sub-scores, classifier probability, and a human-readable explanation.
7. Backend persists the decision and analyst outcome to the audit trail
   (Flyway-migrated schema) and exposes it to the frontend queue.
8. Frontend displays queued alerts, candidate matches, and explanation text
   for analyst review; analyst decisions are appended to the immutable
   audit log.

## Why a classifier instead of a hand-tuned formula

The original design combined similarity + jurisdiction + amount with fixed
weights and thresholds chosen by inspection. This has no learned component
and cannot be justified/tuned against data. The logistic regression
classifier replaces the hand-tuned formula with weights fitted on labeled
training data (`ml-service/data/training_cases.csv`), while remaining fully
inspectable (`GET /model/info` exposes the learned coefficients) -- which
matters for the audit/explainability requirement.

## Train/serve consistency

Both the `/screen` endpoint and the offline evaluation script
(`ml-service/evaluation/run_evaluation.py`) call the same
`app.services.features.extract_features` function, so the evaluated
metrics are guaranteed to reflect exactly what the running service does.
