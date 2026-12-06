# Model Ladder Results

Training variation styles: 0,1,2,3,4 (0-3 character edits, 4 reorder, 5 partial)

Watchlist: 120 fictional entities · seeds: 5 · embedding backend: tfidf-char-ngram (offline fallback) · context shortcut removed (country/amount decorrelated from label)

Threshold-free metrics on name-variation slices never used in training. AP = average precision; R@1%FPR / R@5%FPR = recall when at most 1% / 5% of clean payments may be flagged. Synthetic data: an internal-validity check, not real OFAC performance.

### Word reordering (unseen)

| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |
|---|---|---|---|---|
| T1 Logistic regression (4 features) | 0.993 ± 0.002 | 0.997 ± 0.001 | 0.915 ± 0.053 | 0.999 ± 0.002 |
| T2a Logistic regression (rich features) | 0.999 ± 0.002 | 1.000 ± 0.001 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| T2b Gradient boosting (rich features) | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| Reference: difflib similarity only | 0.818 ± 0.014 | 0.894 ± 0.007 | 0.403 ± 0.048 | 0.430 ± 0.038 |
| Reference: embedding similarity only | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |

### Partial name (unseen)

| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |
|---|---|---|---|---|
| T1 Logistic regression (4 features) | 0.949 ± 0.003 | 0.976 ± 0.002 | 0.579 ± 0.053 | 0.848 ± 0.020 |
| T2a Logistic regression (rich features) | 0.964 ± 0.005 | 0.983 ± 0.002 | 0.705 ± 0.038 | 0.898 ± 0.019 |
| T2b Gradient boosting (rich features) | 0.968 ± 0.014 | 0.988 ± 0.005 | 0.572 ± 0.186 | 0.997 ± 0.007 |
| Reference: difflib similarity only | 0.866 ± 0.008 | 0.939 ± 0.003 | 0.263 ± 0.032 | 0.559 ± 0.047 |
| Reference: embedding similarity only | 0.971 ± 0.003 | 0.987 ± 0.001 | 0.658 ± 0.024 | 0.949 ± 0.024 |

### All unseen variants

| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |
|---|---|---|---|---|
| T1 Logistic regression (4 features) | 0.986 ± 0.001 | 0.987 ± 0.001 | 0.747 ± 0.040 | 0.924 ± 0.010 |
| T2a Logistic regression (rich features) | 0.991 ± 0.001 | 0.991 ± 0.001 | 0.853 ± 0.019 | 0.949 ± 0.009 |
| T2b Gradient boosting (rich features) | 0.993 ± 0.003 | 0.994 ± 0.002 | 0.786 ± 0.093 | 0.998 ± 0.004 |
| Reference: difflib similarity only | 0.909 ± 0.004 | 0.917 ± 0.004 | 0.333 ± 0.027 | 0.494 ± 0.032 |
| Reference: embedding similarity only | 0.993 ± 0.001 | 0.994 ± 0.001 | 0.829 ± 0.012 | 0.975 ± 0.012 |

### Character edits (seen types)

| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |
|---|---|---|---|---|
| T1 Logistic regression (4 features) | 0.996 ± 0.001 | 0.998 ± 0.001 | 0.953 ± 0.015 | 0.995 ± 0.007 |
| T2a Logistic regression (rich features) | 0.998 ± 0.001 | 0.999 ± 0.001 | 0.979 ± 0.011 | 0.996 ± 0.007 |
| T2b Gradient boosting (rich features) | 0.999 ± 0.001 | 0.999 ± 0.001 | 0.995 ± 0.003 | 0.999 ± 0.002 |
| Reference: difflib similarity only | 0.999 ± 0.001 | 0.999 ± 0.001 | 0.995 ± 0.005 | 0.997 ± 0.004 |
| Reference: embedding similarity only | 0.989 ± 0.002 | 0.995 ± 0.001 | 0.881 ± 0.019 | 0.974 ± 0.012 |

### Global feature importance (gradient boosting, permutation, drop in AP on unseen variants)

| Feature | Importance |
|---|---|
| embedding_similarity | 0.0681 |
| monge_elkan | 0.0225 |
| jaro_winkler | 0.0185 |
| token_sort_ratio | 0.0177 |
| baseline_similarity | 0.0145 |
| trigram_jaccard | 0.0055 |
| candidate_coverage | 0.0041 |
| token_jaccard | 0.0011 |
| token_set_ratio | 0.0011 |
| embedding_gap | 0.0007 |
| query_coverage | 0.0006 |
| high_amount | 0.0000 |
| jurisdiction_risk | -0.0000 |
| soundex_fraction | -0.0001 |

## Example Shapley explanations (gradient boosting, probability scale)

Contribution of each feature to the match probability relative to the average background case.

**Word-reordered true match** — A IVAN MOROZOV OMAR → predicted match probability 1.00 (background average 0.40)

- token_sort_ratio: +0.231 (value 1.00)
- embedding_similarity: +0.181 (value 1.00)
- monge_elkan: +0.108 (value 1.00)
- token_jaccard: +0.054 (value 1.00)
- candidate_coverage: +0.012 (value 1.00)

**Partial-name true match** — IVAN OMAR MOROZOV → predicted match probability 1.00 (background average 0.40)

- baseline_similarity: +0.188 (value 0.94)
- token_sort_ratio: +0.156 (value 0.94)
- embedding_similarity: +0.154 (value 0.98)
- monge_elkan: +0.055 (value 1.00)
- jaro_winkler: +0.040 (value 0.98)

**Look-alike clean name** — MIKHAIL KARIM NADIR → predicted match probability 0.07 (background average 0.40)

- token_jaccard: -0.284 (value 0.50)
- baseline_similarity: +0.244 (value 0.86)
- token_sort_ratio: -0.146 (value 0.70)
- embedding_similarity: -0.137 (value 0.70)
- jaro_winkler: +0.032 (value 0.95)
