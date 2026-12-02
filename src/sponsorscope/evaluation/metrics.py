"""Small, dependency-light metric helpers used across phases."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def stratified_sample(
    df: pd.DataFrame, stratum: str, n: int, min_per: int = 10, seed: int = 42
) -> pd.DataFrame:
    """Proportional allocation with a floor of min_per per stratum (or all rows if fewer)."""
    sizes = df[stratum].value_counts()
    alloc = {s: min(c, min_per) for s, c in sizes.items()}
    left = n - sum(alloc.values())
    if left > 0:
        spare = {s: sizes[s] - alloc[s] for s in sizes.index}
        total_spare = sum(spare.values())
        for s in sizes.index:
            if total_spare:
                alloc[s] += min(spare[s], int(round(left * spare[s] / total_spare)))
    parts = [df[df[stratum] == s].sample(n=k, random_state=seed) for s, k in alloc.items() if k > 0]
    return pd.concat(parts).reset_index(drop=True)


def weighted_precision_recall(
    sample: pd.DataFrame,
    pred: str,
    truth: str,
    stratum: str,
    stratum_sizes: dict,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict:
    """Population-weighted precision and recall of a binary prediction from a stratified sample,
    with a stratified bootstrap 95% interval."""

    def point(s: pd.DataFrame) -> tuple[float, float]:
        w = s[stratum].map(lambda x: stratum_sizes[x] / (s[stratum] == x).sum())
        tp = (w * (s[pred] & s[truth])).sum()
        fp = (w * (s[pred] & ~s[truth])).sum()
        fn = (w * (~s[pred] & s[truth])).sum()
        prec = tp / (tp + fp) if tp + fp else float("nan")
        rec = tp / (tp + fn) if tp + fn else float("nan")
        return prec, rec

    sample = sample.copy()
    sample[pred] = sample[pred].astype(bool)
    sample[truth] = sample[truth].astype(bool)
    p, r = point(sample)
    rng = np.random.default_rng(seed)
    groups = [g for _, g in sample.groupby(stratum)]
    boots = []
    for _ in range(n_boot):
        bs = pd.concat([g.sample(len(g), replace=True, random_state=rng) for g in groups])
        boots.append(point(bs))
    b = np.array(boots, dtype=float)
    return {
        "precision": p,
        "precision_ci": tuple(np.nanpercentile(b[:, 0], [2.5, 97.5])),
        "recall": r,
        "recall_ci": tuple(np.nanpercentile(b[:, 1], [2.5, 97.5])),
        "n": len(sample),
    }
