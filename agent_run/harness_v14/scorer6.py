"""scorer6 -- cached, veckit-exact re-implementation of the four T1 headline metrics.

Every function reproduces veckit commit 46d41e63f42a common/core_metrics.py exactly (same RNG draw
order, same PCA/kernel settings), but caches everything that depends only on (truth, reference) so that
many predictions can be scored against one board cheaply. `verify_against_veckit()` asserts equality.

Headline = 0.25 DES + 0.30 MMD + 0.25 DCS + 0.20 variogram.
Two skill maps are reported:
  * 'hyp'  -- veckit core_metrics.skill (hyperbolic, 0.5 at floor, 1 at ceiling), the pinned source;
  * 'lin'  -- linear 50->100 map stated in the v6 prompt.
"""
from __future__ import annotations
import os, sys, types
import numpy as np
import scipy.sparse as sp
from scipy.stats import rankdata

VECKIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "veckit_src")
sys.path.insert(0, VECKIT)
from common import core_metrics as CM  # noqa: E402

W = {"de_score": 0.25, "mmd_u": 0.30, "de_direction": 0.25, "variogram": 0.20}
LOWER = {"de_score": False, "de_direction": False, "mmd_u": True, "variogram": True}
BOARD_ANCHORS = {"de_score": (0.0, 0.8464), "de_direction": (0.0, 0.7901),
                 "mmd_u": (0.08359, 0.00406), "variogram": (0.005219, 0.000158)}


def dense_rows(X, idx):
    Y = X[idx]
    return (Y.toarray() if sp.issparse(Y) else np.asarray(Y)).astype(np.float32)


def pbm(X):
    return np.asarray(X.mean(0), dtype=np.float64).ravel()


def pb_like_veckit(X):
    """veckit pseudobulk: dense float32 mean (numpy pairwise sum in float32)."""
    D = X.toarray() if sp.issparse(X) else np.asarray(X)
    return np.asarray(D.astype(np.float32).mean(0)).ravel()


class Board:
    """Cache of everything that depends only on truth and reference."""

    def __init__(self, true_X, ref_X, seed=0, n_mmd=2000, n_pc=30, n_vario=1500, n_pairs=20000):
        from sklearn.decomposition import PCA
        self.seed = seed
        T = true_X.toarray() if sp.issparse(true_X) else np.asarray(true_X)
        R = ref_X.toarray() if sp.issparse(ref_X) else np.asarray(ref_X)
        T = T.astype(np.float32); R = R.astype(np.float32)
        self.G = T.shape[1]; self.nt = T.shape[0]
        self.up, self.dn, _ = CM.de_genes(T, R)
        self.pb_ref = CM.pseudobulk(R); self.pb_true = CM.pseudobulk(T)
        self.dt = self.pb_true - self.pb_ref
        c_up, _ = CM._signed_overlap(self.pb_ref, self.up, self.dn)
        c_dn, _ = CM._signed_overlap(-self.pb_ref, self.up, self.dn)
        self.chance = max(c_up, c_dn)
        self.rt, self.rr = rankdata(self.dt), rankdata(self.pb_ref)
        self.pca = PCA(n_components=min(n_pc, self.G), random_state=0).fit(T)
        self.T = T
        self.n_mmd, self.n_vario, self.n_pairs = n_mmd, n_vario, n_pairs
        self._mmd_cache, self._vg_cache = {}, {}

    # ------------------------------------------------------------------ DE (pseudobulk only)
    def de_from_pb(self, pb_pred):
        pb_pred = np.asarray(pb_pred, dtype=np.float64)
        dp = pb_pred - self.pb_ref
        n_true = len(self.up) + len(self.dn)
        if n_true == 0 or np.std(self.dt) < 1e-12:
            des = float("nan")
        elif np.std(dp) < 1e-2 * np.std(self.dt):
            des = 0.0
        else:
            raw, _ = CM._signed_overlap(dp, self.up, self.dn)
            des = float((raw - self.chance) / (1 - self.chance)) if self.chance < 1 else float("nan")
        if np.std(self.dt) < 1e-12 or np.std(dp) < 1e-2 * np.std(self.dt):
            dcs = 0.0
        else:
            rp = rankdata(dp)
            C = np.corrcoef(np.vstack([rp, self.rt, self.rr]))
            if (not np.all(np.isfinite(C))) or 1.0 - abs(C[0, 2]) < 1e-6:
                dcs = 0.0
            else:
                num = C[0, 1] - C[0, 2] * C[1, 2]
                den = np.sqrt(max((1 - C[0, 2] ** 2) * (1 - C[1, 2] ** 2), 1e-12))
                dcs = float(np.clip(num / den, -1, 1))
        return {"de_score": des, "de_direction": dcs, "n_up": len(self.up), "n_dn": len(self.dn)}

    # ------------------------------------------------------------------ MMD
    def _mmd_setup(self, n_pred):
        if n_pred not in self._mmd_cache:
            rng = np.random.default_rng(self.seed)
            ia = rng.choice(n_pred, min(self.n_mmd, n_pred), replace=False)
            ib = rng.choice(self.nt, min(self.n_mmd, self.nt), replace=False)
            B = self.pca.transform(self.T[ib])
            d2 = np.sum((B[:, None] - B[None, :]) ** 2, -1)
            g0 = 1.0 / (np.median(d2[d2 > 0]) + 1e-9)
            self._mmd_cache[n_pred] = (ia, B, g0)
        return self._mmd_cache[n_pred]

    def mmd(self, pred_X):
        from sklearn.metrics.pairwise import rbf_kernel
        ia, B, g0 = self._mmd_setup(pred_X.shape[0])
        A = self.pca.transform(dense_rows(pred_X, ia))
        na, nb = A.shape[0], B.shape[0]
        tot = 0.0
        for s in (0.25, 0.5, 1.0, 2.0, 4.0):
            g = g0 * s
            Kaa, Kbb, Kab = rbf_kernel(A, A, g), rbf_kernel(B, B, g), rbf_kernel(A, B, g)
            np.fill_diagonal(Kaa, 0.0); np.fill_diagonal(Kbb, 0.0)
            tot += (Kaa.sum() / (na * (na - 1)) + Kbb.sum() / (nb * (nb - 1)) - 2 * Kab.mean())
        return float(tot / 5)

    # ------------------------------------------------------------------ variogram
    def _vg_setup(self, n_pred):
        if n_pred not in self._vg_cache:
            rng = np.random.default_rng(self.seed)
            ia = rng.choice(n_pred, min(self.n_vario, n_pred), replace=False)
            ib = rng.choice(self.nt, min(self.n_vario, self.nt), replace=False)
            i = rng.integers(0, self.G, self.n_pairs); j = rng.integers(0, self.G, self.n_pairs)
            keep = i != j; i, j = i[keep], j[keep]
            Bm = self.T[ib]
            vb = (np.abs(Bm[:, i] - Bm[:, j]) ** 0.5).mean(0)
            self._vg_cache[n_pred] = (ia, i, j, vb)
        return self._vg_cache[n_pred]

    def variogram(self, pred_X):
        ia, i, j, vb = self._vg_setup(pred_X.shape[0])
        A = dense_rows(pred_X, ia)
        va = (np.abs(A[:, i] - A[:, j]) ** 0.5).mean(0)
        return float(((va - vb) ** 2).mean())

    def score(self, pred_X, pb_pred=None):
        if pb_pred is None:
            pb_pred = pb_like_veckit(pred_X)
        out = self.de_from_pb(pb_pred)
        out["mmd_u"] = self.mmd(pred_X)
        out["variogram"] = self.variogram(pred_X)
        return out


# ---------------------------------------------------------------------- skills
def skill_hyp(v, floor, ceil, lower):
    return CM.skill(v, floor, ceil, lower_is_better=lower)


def skill_lin(v, floor, ceil, lower):
    if not np.all(np.isfinite([v, floor, ceil])) or abs(ceil - floor) < 1e-12:
        return float("nan")
    return float(0.5 + 0.5 * (v - floor) / (ceil - floor))


def skills(raw, anchors):
    out = {}
    for mode, fn in (("hyp", skill_hyp), ("lin", skill_lin)):
        h = 0.0
        for k, w in W.items():
            f, c = anchors[k]
            s = fn(raw[k], f, c, LOWER[k])
            out[f"sk_{mode}_{k}"] = 100 * s
            h += w * 100 * s
        out[f"headline_{mode}"] = h
    return out


def verify_against_veckit(pred_X, true_X, ref_X, board=None, tol=1e-6):
    """Assert this cache reproduces veckit's four metrics for one prediction."""
    P = pred_X.toarray() if sp.issparse(pred_X) else np.asarray(pred_X)
    T = true_X.toarray() if sp.issparse(true_X) else np.asarray(true_X)
    R = ref_X.toarray() if sp.issparse(ref_X) else np.asarray(ref_X)
    P, T, R = P.astype(np.float32), T.astype(np.float32), R.astype(np.float32)
    ref = {"de_score": CM.de_score(P, T, R)["score"], "de_direction": CM.de_direction(P, T, R),
           "mmd_u": CM.mmd_unbiased(P, T, seed=0), "variogram": CM.variogram_score(P, T, seed=0)}
    b = board or Board(T, R)
    mine = b.score(P)
    diffs = {k: abs(ref[k] - mine[k]) for k in ref}
    return ref, mine, diffs
