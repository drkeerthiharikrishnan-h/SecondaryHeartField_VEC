"""Local scoring with the official veckit metric code, plus the published skill transform.

The skill map is applied FORWARD only (raw metric -> skill) to self-derived proxy anchors. There is no
inverse map anywhere in this harness, and board skills are never converted back to raw metric values
(Rules s10: scores are for selection, never computation).
"""
from __future__ import annotations

import numpy as np
from scipy.stats import spearmanr

from common.core_metrics import de_score, de_direction, mmd_unbiased, variogram_score, pseudobulk

WEIGHTS = {"de_score": 0.25, "de_direction": 0.25, "mmd_u": 0.30, "variogram": 0.20}
BOARD_ANCHORS_T1VAL = {"de_score": (0.0, 0.8464), "de_direction": (0.0, 0.7901),
                       "mmd_u": (0.08359, 0.00406), "variogram": (0.005219, 0.000158)}


def dense(X):
    return X.toarray() if hasattr(X, "toarray") else np.asarray(X)


def raw_metrics(pred_X, true_X, ref_X, seed=0):
    P, T, R = dense(pred_X), dense(true_X), dense(ref_X)
    return {"de_score": de_score(P, T, R)["score"], "de_direction": de_direction(P, T, R),
            "mmd_u": mmd_unbiased(P, T, seed=seed), "variogram": variogram_score(P, T, seed=seed)}


def skill(raw, anchors):
    out = {}
    for k, (fl, ce) in anchors.items():
        d = abs(raw[k] - ce); dfl = abs(fl - ce)
        out[k] = min(dfl / (dfl + d), 1.0) if np.isfinite(raw[k]) else 0.0
    out["headline"] = 100 * sum(WEIGHTS[k] * out[k] for k in WEIGHTS)
    return out


def delta_gate(pred_X, ref_X):
    """F2-style sanity: the predicted change must not be a restatement of reference expression level."""
    dp = pseudobulk(dense(pred_X)) - pseudobulk(dense(ref_X))
    pr = pseudobulk(dense(ref_X))
    expressed = pr > 0.01
    rho = spearmanr(dp[expressed], pr[expressed]).correlation
    return {"rho_delta_ref": float(rho), "n_abs_ge_0.25": int((np.abs(dp) >= 0.25).sum()),
            "n_up": int((dp >= 0.25).sum()), "n_dn": int((dp <= -0.25).sum())}
