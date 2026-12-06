# Enhancement plan: reviewer feedback to implementation

| Reviewer point | Response | Status |
|---|---|---|
| 1. Acronyms and domain context | `docs/GLOSSARY_AND_DOMAIN.md` (primer + 40-term glossary); reuse as a chapter in the mid-sem and final reports | Done |
| 2. Focus on ML and NLP | Evaluation is organised as a **model ladder**; lexical NLP features, embeddings, Shapley explanations are the centre of the work | Done (tiers 1-2); tiers 3-4 scripted |
| 3. Better, deeper models | Tier 2a/2b (rich features, gradient boosting) run and evaluated. Tier 3 (fine-tuned name encoder) and Tier 4 (cross-encoder re-ranker) are implemented as training scripts plus a ladder hook | 2 done; 3-4 need an environment with model downloads |
| 4. RAG / advanced techniques | `app/services/case_assistant.py`, `POST /case-summary`: grounded analyst summary with citation checking; template mode by default, LLM mode optional | Done (template mode tested; LLM mode untested) |
| 5. End-to-end and code walkthrough | `docs/END_TO_END_WALKTHROUGH.md` with real numbers and a code map | Done |

## Model ladder
| Tier | Model | Code |
|---|---|---|
| 1 | Logistic regression, 4 features | `classifier.py` |
| 2a | Logistic regression, 14 features (embedding, gap, 9 lexical, context) | `lexical_features.py`, `run_model_ladder.py` |
| 2b | Gradient boosting + exact Shapley explanations | `explain_shapley.py` |
| 3 | Fine-tuned sentence encoder (contrastive, hard negatives) | `training/finetune_name_encoder.py`, `SBERT_MODEL=<path>` |
| 4 | Bi-encoder retrieval + cross-encoder re-rank score as a feature | `training/train_cross_encoder.py`, `--cross-encoder <path>` |
| 5 | RAG case assistant (advisory, does not change the decision) | `case_assistant.py` |

Run: `python evaluation/run_model_ladder.py --seeds 5` (about 2 minutes). Variants: `--train-styles 0,1,2,3,5 --tag _holdout_reorder`,
`--keep-context-shortcut`, `--backend sbert`, `--cross-encoder <path>`.

## What the experiments show (offline TF-IDF embedding, 120 fictional entities, 5 seeds)
Threshold-free metrics on variation types never seen in training. Context shortcut removed (see below).

| Protocol | Slice | T1 LR-4 (AP / R@5%FPR) | T2a LR-rich | T2b GBM | Embedding only (no training) |
|---|---|---|---|---|---|
| Train char edits only | all unseen | 0.973 / 0.844 | 0.978 / 0.867 | 0.976 / 0.869 | 0.993 / 0.975 |
| Train char + partial | reorder | 0.989 / 0.997 | 0.994 / 1.000 | 0.998 / 1.000 | 1.000 / 1.000 |
| Train char + reorder | partial | 0.949 / 0.848 | 0.964 / 0.898 | 0.968 / 0.997 | 0.971 / 0.949 |

Findings to report honestly:
1. **A dataset shortcut was found and removed.** In the original synthetic data every true match carried an elevated-risk country, so
   `jurisdiction_risk` revealed the label (it ranked first in feature importance). After decorrelating country and amount from the label,
   its importance fell to about 0 and the amount feature also carried no signal. Earlier headline numbers partly reflected this shortcut.
2. **Training on character edits alone teaches the wrong cue.** Trained models then underperform raw embedding similarity on unseen word
   reordering and partial names. When training includes some structural variation, richer features and gradient boosting do help
   (for example recall at 1% FPR on reordering rises from 0.83 to 0.99).
3. **The TF-IDF fallback is order-insensitive by construction**, which is why embedding-only looks perfect on reordering. Repeat every
   table with MiniLM, the fine-tuned encoder and the cross-encoder before drawing conclusions about deep models.
4. **Synthetic names are easy.** Models saturate (AP above 0.97), which cannot justify deeper models. The real SDN names (approved) plus
   harder cases (transliteration, combined edits, common names, initials) are needed to separate the tiers.

## Not executed in the authoring environment
- Tiers 3 and 4 (need `sentence-transformers`, `torch`, model downloads) and the LLM mode of the case assistant (needs an API key).
- The Java backend changes (no JDK/Maven available); build and run them before relying on them.
- Real SDN data: download `sdn.xml`, set `OFAC_REMOTE_REFRESH=true` once, and export it to the seed CSV for evaluation.

## Schedule
| Window | Work |
|---|---|
| To mid-Dec | Load real SDN names; add transliteration and combined-edit variants; run tiers 1-2 on it; write domain chapter from the glossary |
| 18-25 Dec (mid-sem report) | Tier 3 fine-tuning, MiniLM comparison, first full ladder table, walkthrough document |
| 26 Dec - 21 Jan | Tier 4 cross-encoder, RAG evaluation (citation grounding, analyst usefulness), confidence intervals, demonstrator updates |
| Final report | Complete ladder with significance tests, error analysis, limitations, ethics (no real PII to external LLMs) |
