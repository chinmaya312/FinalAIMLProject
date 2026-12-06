"""
Exact (interventional) Shapley values for a tabular model with few features.

For n features there are 2^n coalitions, so this is exact and practical up to
about n = 14. The value of a coalition S is the model output averaged over a
background sample in which the features outside S are replaced by background
values. Contributions sum to f(x) - E[f(background)] (the efficiency
property), which makes the explanation faithful for non-linear models such as
gradient boosting. For larger models use the `shap` package.
"""
from __future__ import annotations

from math import factorial

import numpy as np


def shapley_values(predict, x: np.ndarray, background: np.ndarray) -> tuple[np.ndarray, float, float]:
    """
    predict:    callable (m, n) array -> (m,) scores (e.g. probability of match)
    x:          (n,) instance to explain
    background: (b, n) reference rows
    returns:    (values (n,), base_value, prediction)
    """
    n = x.shape[0]
    if n > 14:
        raise ValueError("Exact Shapley is limited to 14 features; use the shap package for more.")
    b = background.shape[0]
    masks = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1).astype(bool)  # (2^n, n)
    # Build all hybrids in one batch: where mask is True take x, else background.
    hybrids = np.where(masks[:, None, :], x[None, None, :], background[None, :, :])  # (2^n, b, n)
    f = predict(hybrids.reshape(-1, n)).reshape(2 ** n, b).mean(axis=1)  # (2^n,)

    weights = [factorial(k) * factorial(n - k - 1) / factorial(n) for k in range(n)]
    sizes = masks.sum(axis=1)
    values = np.zeros(n)
    for i in range(n):
        bit = 1 << i
        for mask_idx in range(2 ** n):
            if mask_idx & bit:
                continue
            values[i] += weights[sizes[mask_idx]] * (f[mask_idx | bit] - f[mask_idx])
    return values, float(f[0]), float(f[-1])
