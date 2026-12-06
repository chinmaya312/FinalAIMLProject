# Model Ladder Results

Watchlist: 120 fictional entities · seeds: 5 · embedding backend: tfidf-char-ngram (offline fallback) · context shortcut removed (country/amount decorrelated from label)

Threshold-free metrics on name-variation slices never used in training. AP = average precision; R@1%FPR / R@5%FPR = recall when at most 1% / 5% of clean payments may be flagged. Synthetic data: an internal-validity check, not real OFAC performance.

### Word reordering (unseen)

| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |
|---|---|---|---|---|
| T1 Logistic regression (4 features) | 0.966 ± 0.005 | 0.984 ± 0.003 | 0.639 ± 0.030 | 0.903 ± 0.055 |
| T2a Logistic regression (rich features) | 0.971 ± 0.014 | 0.986 ± 0.007 | 0.716 ± 0.111 | 0.898 ± 0.091 |
| T2b Gradient boosting (rich features) | 0.980 ± 0.023 | 0.992 ± 0.010 | 0.740 ± 0.271 | 0.940 ± 0.134 |
| Reference: difflib similarity only | 0.818 ± 0.014 | 0.894 ± 0.007 | 0.403 ± 0.048 | 0.430 ± 0.038 |
| Reference: embedding similarity only | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |

### Partial name (unseen)

| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |
|---|---|---|---|---|
| T1 Logistic regression (4 features) | 0.932 ± 0.003 | 0.969 ± 0.001 | 0.481 ± 0.064 | 0.785 ± 0.032 |
| T2a Logistic regression (rich features) | 0.946 ± 0.015 | 0.973 ± 0.008 | 0.575 ± 0.116 | 0.835 ± 0.053 |
| T2b Gradient boosting (rich features) | 0.926 ± 0.020 | 0.969 ± 0.007 | 0.415 ± 0.173 | 0.798 ± 0.053 |
| Reference: difflib similarity only | 0.866 ± 0.008 | 0.939 ± 0.003 | 0.263 ± 0.032 | 0.559 ± 0.047 |
| Reference: embedding similarity only | 0.971 ± 0.003 | 0.987 ± 0.001 | 0.658 ± 0.024 | 0.949 ± 0.024 |

### All unseen variants

| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |
|---|---|---|---|---|
| T1 Logistic regression (4 features) | 0.973 ± 0.002 | 0.977 ± 0.002 | 0.560 ± 0.043 | 0.844 ± 0.043 |
| T2a Logistic regression (rich features) | 0.978 ± 0.008 | 0.980 ± 0.007 | 0.645 ± 0.112 | 0.867 ± 0.069 |
| T2b Gradient boosting (rich features) | 0.976 ± 0.011 | 0.980 ± 0.008 | 0.577 ± 0.218 | 0.869 ± 0.077 |
| Reference: difflib similarity only | 0.909 ± 0.004 | 0.917 ± 0.004 | 0.333 ± 0.027 | 0.494 ± 0.032 |
| Reference: embedding similarity only | 0.993 ± 0.001 | 0.994 ± 0.001 | 0.829 ± 0.012 | 0.975 ± 0.012 |

### Character edits (seen types)

| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |
|---|---|---|---|---|
| T1 Logistic regression (4 features) | 0.997 ± 0.001 | 0.999 ± 0.001 | 0.972 ± 0.005 | 0.997 ± 0.004 |
| T2a Logistic regression (rich features) | 0.999 ± 0.001 | 0.999 ± 0.001 | 0.993 ± 0.005 | 0.997 ± 0.004 |
| T2b Gradient boosting (rich features) | 0.999 ± 0.001 | 0.999 ± 0.001 | 0.998 ± 0.002 | 0.998 ± 0.002 |
| Reference: difflib similarity only | 0.999 ± 0.001 | 0.999 ± 0.001 | 0.995 ± 0.005 | 0.997 ± 0.004 |
| Reference: embedding similarity only | 0.989 ± 0.002 | 0.995 ± 0.001 | 0.881 ± 0.019 | 0.974 ± 0.012 |

### Global feature importance (gradient boosting, permutation, drop in AP on unseen variants)

| Feature | Importance |
|---|---|
| jaro_winkler | 0.0711 |
| embedding_similarity | 0.0707 |
| baseline_similarity | 0.0612 |
| monge_elkan | 0.0401 |
| trigram_jaccard | 0.0341 |
| token_sort_ratio | 0.0250 |
| candidate_coverage | 0.0084 |
| embedding_gap | 0.0082 |
| token_set_ratio | 0.0070 |
| token_jaccard | 0.0037 |
| query_coverage | 0.0017 |
| jurisdiction_risk | 0.0002 |
| high_amount | -0.0001 |
| soundex_fraction | -0.0006 |

## Example Shapley explanations (gradient boosting, probability scale)

Contribution of each feature to the match probability relative to the average background case.

**Word-reordered true match** — A IVAN MOROZOV OMAR → predicted match probability 0.46 (background average 0.40)

- baseline_similarity: -0.152 (value 0.63)
- token_sort_ratio: +0.115 (value 1.00)
- monge_elkan: +0.081 (value 1.00)
- token_jaccard: -0.074 (value 1.00)
- candidate_coverage: +0.043 (value 1.00)

**Partial-name true match** — IVAN OMAR MOROZOV → predicted match probability 1.00 (background average 0.40)

- baseline_similarity: +0.299 (value 0.94)
- jaro_winkler: +0.139 (value 0.98)
- token_sort_ratio: +0.080 (value 0.94)
- monge_elkan: +0.056 (value 1.00)
- token_jaccard: -0.031 (value 0.75)

**Look-alike clean name** — MIKHAIL KARIM NADIR → predicted match probability 0.00 (background average 0.40)

- token_jaccard: -0.128 (value 0.50)
- token_sort_ratio: -0.121 (value 0.70)
- monge_elkan: -0.088 (value 0.88)
- baseline_similarity: -0.065 (value 0.86)
- jaro_winkler: +0.058 (value 0.95)
