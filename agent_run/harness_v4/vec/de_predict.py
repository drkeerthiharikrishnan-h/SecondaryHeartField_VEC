"""Predict the pseudobulk change Delta(gene) of the next stage from permissible signals.

DE gene recovery and change direction depend on a prediction only through the ranks of its pseudobulk change
against the reference, so Delta is predicted and scored on its own (fast), then applied to real donor cells
as a gentle count-space nudge (strength lambda, chosen on the full headline).

Stages are given as dicts {"X": log1p CP10K CSR, "genes": [...], "ct": labels}. Cell types are label-free:
k-means on a joint PCA of the two observed stages, so every dataset is treated identically.

Signals (each standardised to unit s.d. over expressed genes):
  pb     raw pseudobulk change A -> B (continue the whole observed change)
  within within-type change A -> B weighted by B's composition (maturation without composition)
  comp   change implied by continuing the composition shift one more step
  clock  cross-dataset consensus: the mean standardised change of the same gene over OTHER released ladders
         (never the dataset's own target interval)
  late   per-lineage late maturation direction (Feng E14.5), when provided
  level  reference expression level (the depth / scale term)
"""
from __future__ import annotations

import numpy as np
from scipy import sparse

SEX_BATCH = {"Xist", "Tsix", "Ddx3y", "Eif2s3y", "Kdm5d", "Uty", "Jpx"}


def pb(X):
    return np.asarray(X.mean(0)).ravel()


def clusters(XA, XB, k=20, seed=0):
    from sklearn.cluster import MiniBatchKMeans
    from sklearn.decomposition import TruncatedSVD
    A = sparse.vstack([XA, XB]).tocsr()
    var = np.asarray(A.multiply(A).mean(0)).ravel() - pb(A) ** 2
    hv = np.argsort(-var)[:2000]
    Z = TruncatedSVD(30, random_state=seed).fit_transform(A[:, hv])
    lab = MiniBatchKMeans(k, random_state=seed, n_init=3).fit_predict(Z)
    return lab[: XA.shape[0]], lab[XA.shape[0]:]


def _std(v, expressed):
    s = v[expressed].std()
    return v / s if s > 0 else v * 0


def features(A, B, genes, ladders=(), late=None, k=20):
    """A, B: earlier and reference stage dicts on `genes`. ladders: list of (genes_L, delta_L) from other datasets."""
    XA, XB = A["X"], B["X"]
    la, lb = clusters(XA, XB, k)
    pa, pbb = pb(XA), pb(XB)
    expressed = np.maximum(pa, pbb) > 0.01
    f = {"pb": pbb - pa}
    sa = np.bincount(la, minlength=k) / len(la); sb = np.bincount(lb, minlength=k) / len(lb)
    within = np.zeros(len(genes)); comp = np.zeros(len(genes))
    sb_next = np.where(sa > 0, sb * sb / np.maximum(sa, 1e-6), sb); sb_next /= sb_next.sum()
    for c in range(k):
        ma = pb(XA[la == c]) if (la == c).sum() >= 20 else None
        mb = pb(XB[lb == c]) if (lb == c).sum() >= 20 else None
        if mb is None: continue
        if ma is not None: within += sb[c] * (mb - ma)
        comp += (sb_next[c] - sb[c]) * mb
    f["within"], f["comp"] = within, comp
    clock = np.zeros(len(genes)); n = np.zeros(len(genes))
    gpos = {g: i for i, g in enumerate(genes)}
    for gL, dL in ladders:
        e = np.abs(dL) > 0
        dz = dL / (dL[e].std() + 1e-9)
        for g, v in zip(gL, dz):
            i = gpos.get(g)
            if i is not None: clock[i] += v; n[i] += 1
    f["clock"] = np.where(n > 0, clock / np.maximum(n, 1), 0.0)
    if late is not None: f["late"] = late
    # literature: embryonic -> fetal myocyte maturation direction (mechanism-level, sign only)
    from .literature_priors import MYOCYTE_MATURATION
    lit = np.zeros(len(genes))
    for g in MYOCYTE_MATURATION["up"][0]:
        if g in gpos: lit[gpos[g]] = 1.0
    for g in MYOCYTE_MATURATION["down"][0]:
        if g in gpos: lit[gpos[g]] = -1.0
    f["lit"] = lit
    f["level"] = pbb.copy()
    mask = np.array([g not in SEX_BATCH and not str(g).startswith("Gm") for g in genes])
    return {k_: _std(v, expressed) * mask for k_, v in f.items()}, pbb


def combine(feats, w):
    return sum(w.get(k, 0.0) * v for k, v in feats.items())


def delta_scores(delta, pb_ref, XT, XR, scale=0.3):
    """Official de_score / de_direction for a prediction whose pseudobulk is pb_ref + scale * delta."""
    from common.core_metrics import de_score, de_direction
    P = (pb_ref + scale * delta / (np.abs(delta).max() + 1e-12))[None, :]
    P = np.clip(P, 0, None)
    T = XT.toarray() if hasattr(XT, "toarray") else XT
    R = XR.toarray() if hasattr(XR, "toarray") else XR
    return de_score(P, T, R)["score"], de_direction(P, T, R)
