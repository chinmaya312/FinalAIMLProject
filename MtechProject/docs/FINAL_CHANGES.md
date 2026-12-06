# Final-submission enhancements

## ML service (`ml-service/`)
| Change | Where | Why |
|---|---|---|
| Live OFAC download is **off by default** (`OFAC_REMOTE_REFRESH=false`) | `app/main.py` | Demo and evaluation now use the same 20-entity synthetic watchlist, matching the stated scope |
| Embedding backend selectable (`EMBEDDING_BACKEND=auto\|sbert\|tfidf`); `sbert` fails loudly instead of silently falling back | `app/services/embedding_backend.py` | Final results can be guaranteed to come from sentence embeddings |
| Watchlist vectors cached instead of re-encoded per request | `app/services/features.py` | Removes per-request cost proportional to watchlist size |
| Feature-level explanations: `featureContributions` (coefficient x value, plus intercept) sum exactly to the model logit; also returned `thresholds`, `modelVersion` | `classifier.py`, `main.py` | Decision-level explainability that is faithful, not a text template |
| Regression tests | `tests/test_pipeline.py` | Thresholds, contribution faithfulness, no remote refresh, reproducible data |

## Evaluation (`ml-service/evaluation/run_final_evaluation.py`)
Multi-seed (default 10) fresh train / validation / test draws; separate slices for word reordering, partial names and seen character edits; thresholds chosen on a validation split; pooled bootstrap 95% CIs and paired differences; feature ablation; precision-recall curves; runs per embedding backend.
Run: `python evaluation/run_final_evaluation.py --backends tfidf,sbert` (needs `pip install -r requirements-dev.txt`; sbert is skipped if unavailable). Output: `evaluation/results/FINAL_EVALUATION.md`, `seed_metrics_*.csv`, `pr_curve_*.png`.
The original single-run `run_evaluation.py` is unchanged and still reproduces the Abstract-VIVA numbers.

## Backend (`backend/`) - not compiled in the authoring environment, build and test before submitting
| Change | Why |
|---|---|
| **Fail-safe**: if the ML service is unreachable the payment is routed to REVIEW with an explicit "ML unavailable" reason (no fabricated scores or candidate names) | Previously it could auto-clear low-value payments |
| **Tamper-evident audit chain**: each audit row stores SHA-256 of its content + previous hash; `GET /api/screening/audit/verify` re-computes the chain | Replaces the unsupported "immutable" claim with something verifiable |
| Audit entity `@Immutable`; audit repository exposes only insert/read (no update/delete) | Append-only in the application layer |
| Audit rows now record model backend, model version, explanation text, feature contributions and thresholds (Flyway `V3`) | Every decision is reproducible |

Wording to use in the dissertation: the audit log is *append-only by design and tamper-evident via a hash chain*. It is not protected against someone who rewrites the whole chain or truncates its tail; anchoring the latest hash externally would address that.

## Frontend
Analyst panel shows per-feature contributions and the model used; audit list shows model and short row hash.
