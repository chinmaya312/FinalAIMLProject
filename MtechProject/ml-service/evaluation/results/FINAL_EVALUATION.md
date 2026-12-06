# Final Evaluation Report

Seeds: 10 (42..51) · variants per entity: 5 · all data synthetic (20-entity fictional watchlist).

These are internal-validity checks on matching behaviour, not validated performance on real OFAC cases.

## Embedding backend: tfidf-char-ngram (offline fallback)

### Original fixed thresholds (baseline ≥ 80, rule ≥ 45, ML ≥ 0.40) — mean ± sd over seeds

**Word reordering (unseen)**

| Method | Precision | Recall | F1 | FPR | Review rate |
|---|---|---|---|---|---|
| Baseline (difflib) | 0.970 ± 0.006 | 0.338 ± 0.072 | 0.498 ± 0.078 | 0.005 ± 0.000 | 0.116 ± 0.024 |
| Rule-based hybrid | 0.888 ± 0.028 | 0.855 ± 0.034 | 0.871 ± 0.016 | 0.055 ± 0.016 | 0.321 ± 0.020 |
| ML hybrid (proposed) | 0.971 ± 0.015 | 0.995 ± 0.005 | 0.983 ± 0.009 | 0.015 ± 0.008 | 0.342 ± 0.005 |

**Partial name (unseen)**

| Method | Precision | Recall | F1 | FPR | Review rate |
|---|---|---|---|---|---|
| Baseline (difflib) | 0.987 ± 0.001 | 0.788 ± 0.042 | 0.876 ± 0.027 | 0.005 ± 0.000 | 0.266 ± 0.014 |
| Rule-based hybrid | 0.902 ± 0.026 | 0.994 ± 0.008 | 0.945 ± 0.013 | 0.055 ± 0.016 | 0.368 ± 0.012 |
| ML hybrid (proposed) | 0.971 ± 0.015 | 0.994 ± 0.008 | 0.982 ± 0.008 | 0.015 ± 0.008 | 0.341 ± 0.007 |

**All unseen variants**

| Method | Precision | Recall | F1 | FPR | Review rate |
|---|---|---|---|---|---|
| Baseline (difflib) | 0.991 ± 0.001 | 0.563 ± 0.040 | 0.717 ± 0.033 | 0.005 ± 0.000 | 0.284 ± 0.020 |
| Rule-based hybrid | 0.945 ± 0.015 | 0.925 ± 0.018 | 0.934 ± 0.007 | 0.055 ± 0.016 | 0.489 ± 0.016 |
| ML hybrid (proposed) | 0.985 ± 0.008 | 0.994 ± 0.004 | 0.990 ± 0.004 | 0.015 ± 0.008 | 0.505 ± 0.005 |

**Character edits (seen types)**

| Method | Precision | Recall | F1 | FPR | Review rate |
|---|---|---|---|---|---|
| Baseline (difflib) | 0.990 ± 0.000 | 1.000 ± 0.000 | 0.995 ± 0.000 | 0.005 ± 0.000 | 0.337 ± 0.000 |
| Rule-based hybrid | 0.902 ± 0.026 | 1.000 ± 0.000 | 0.949 ± 0.015 | 0.055 ± 0.016 | 0.370 ± 0.011 |
| ML hybrid (proposed) | 0.971 ± 0.015 | 1.000 ± 0.000 | 0.985 ± 0.008 | 0.015 ± 0.008 | 0.343 ± 0.005 |

### Thresholds chosen on a validation split (max F1) — mean ± sd over seeds

_Note: the validation split contains only character-level variants (the types seen in training), so thresholds tuned on it can be too strict for unseen variation types. This is a genuine limitation of threshold selection under distribution shift._

**Word reordering (unseen)**

| Method | Precision | Recall | F1 | FPR | Review rate |
|---|---|---|---|---|---|
| Baseline (difflib) | 1.000 ± 0.000 | 0.247 ± 0.068 | 0.392 ± 0.088 | 0.000 ± 0.000 | 0.082 ± 0.023 |
| Rule-based hybrid | 0.998 ± 0.005 | 0.628 ± 0.053 | 0.770 ± 0.040 | 0.001 ± 0.002 | 0.210 ± 0.018 |
| ML hybrid (proposed) | 1.000 ± 0.000 | 0.755 ± 0.045 | 0.860 ± 0.029 | 0.000 ± 0.000 | 0.252 ± 0.015 |

**Partial name (unseen)**

| Method | Precision | Recall | F1 | FPR | Review rate |
|---|---|---|---|---|---|
| Baseline (difflib) | 1.000 ± 0.000 | 0.179 ± 0.034 | 0.302 ± 0.050 | 0.000 ± 0.000 | 0.060 ± 0.011 |
| Rule-based hybrid | 0.999 ± 0.004 | 0.779 ± 0.034 | 0.875 ± 0.023 | 0.001 ± 0.002 | 0.260 ± 0.011 |
| ML hybrid (proposed) | 1.000 ± 0.000 | 0.766 ± 0.066 | 0.866 ± 0.042 | 0.000 ± 0.000 | 0.255 ± 0.022 |

**All unseen variants**

| Method | Precision | Recall | F1 | FPR | Review rate |
|---|---|---|---|---|---|
| Baseline (difflib) | 1.000 ± 0.000 | 0.213 ± 0.037 | 0.350 ± 0.050 | 0.000 ± 0.000 | 0.106 ± 0.019 |
| Rule-based hybrid | 0.999 ± 0.002 | 0.704 ± 0.027 | 0.825 ± 0.019 | 0.001 ± 0.002 | 0.352 ± 0.013 |
| ML hybrid (proposed) | 1.000 ± 0.000 | 0.761 ± 0.046 | 0.863 ± 0.029 | 0.000 ± 0.000 | 0.380 ± 0.023 |

**Character edits (seen types)**

| Method | Precision | Recall | F1 | FPR | Review rate |
|---|---|---|---|---|---|
| Baseline (difflib) | 1.000 ± 0.000 | 0.995 ± 0.016 | 0.997 ± 0.008 | 0.000 ± 0.000 | 0.332 ± 0.005 |
| Rule-based hybrid | 0.999 ± 0.003 | 0.995 ± 0.010 | 0.997 ± 0.005 | 0.001 ± 0.002 | 0.332 ± 0.003 |
| ML hybrid (proposed) | 1.000 ± 0.000 | 0.991 ± 0.016 | 0.995 ± 0.008 | 0.000 ± 0.000 | 0.330 ± 0.005 |

Mean selected thresholds: Baseline (difflib) = 94.10, Rule-based hybrid = 61.40, ML hybrid (proposed) = 0.75

### Pooled bootstrap 95% CIs (unseen variants, fixed thresholds)

| Method | Precision | Recall | F1 | FPR |
|---|---|---|---|---|
| Baseline (difflib) | [0.985, 0.996] | [0.542, 0.584] | [0.701, 0.736] | [0.002, 0.008] |
| Rule-based hybrid | [0.934, 0.954] | [0.912, 0.936] | [0.926, 0.942] | [0.045, 0.065] |
| ML hybrid (proposed) | [0.980, 0.990] | [0.991, 0.997] | [0.987, 0.993] | [0.010, 0.020] |

Paired differences (an interval excluding 0 indicates a reliable difference):

| Comparison | Δ Recall | Δ F1 | Δ FPR |
|---|---|---|---|
| ml - baseline | [+0.409, +0.453] | [+0.254, +0.289] | [+0.006, +0.014] |
| ml - rule | [+0.059, +0.081] | [+0.048, +0.063] | [-0.049, -0.031] |

Average precision (unseen variants): Baseline (difflib) = 0.977, Rule-based hybrid = 0.987, ML hybrid (proposed) = 0.999

### Feature ablation (ML hybrid, unseen variants, threshold 0.40)

| Features | Recall | F1 | FPR |
|---|---|---|---|
| all four features | 0.994 ± 0.004 | 0.990 ± 0.004 | 0.015 ± 0.008 |
| without baseline_similarity | 0.999 ± 0.002 | 0.984 ± 0.005 | 0.032 ± 0.011 |
| without embedding_similarity | 0.886 ± 0.017 | 0.933 ± 0.010 | 0.013 ± 0.005 |
| without jurisdiction_risk | 0.997 ± 0.003 | 0.986 ± 0.005 | 0.026 ± 0.009 |
| without high_amount | 0.998 ± 0.003 | 0.995 ± 0.003 | 0.008 ± 0.006 |
| embedding_similarity only | 1.000 ± 0.000 | 0.962 ± 0.005 | 0.078 ± 0.012 |
| baseline_similarity only | 0.826 ± 0.031 | 0.891 ± 0.017 | 0.027 ± 0.005 |

### Mean learned coefficients (log-odds per unit feature)

| baseline_similarity | embedding_similarity | jurisdiction_risk | high_amount | intercept |
|---|---|---|---|---|
| +3.71 | +3.80 | +1.66 | +0.58 | -5.74 |
