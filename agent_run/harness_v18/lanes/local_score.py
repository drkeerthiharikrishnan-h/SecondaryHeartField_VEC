"""Lane-local RELATIVE scorer (local anchors) for harness_v15 lane groundwork.

NOT the calibrated scorer-service (that is built in parallel). Every number produced here is
'relative, local anchors': the floor (copy_last / wt_identity) and the half-vs-half ceiling are
measured on the replica board itself, so skills are comparable between variants on the same replica
but not to the live board.

Inputs : veckit metric functions imported DIRECTLY from AR/harness_v14/veckit_src (pinned reference):
         common/core_metrics.py (de_score, de_direction, severity_slope, mmd_unbiased, variogram_score,
         skill) and common/shape_metrics.py (d2_distance, occupancy_dice, scale_log_ratio).
         neighborhood_mmd is not in veckit_src (no T2/ folder vendored); it is reproduced here verbatim
         from veckit 0.1.2 T2/metrics.py (k=15 spatial-kNN pseudobulk -> mmd_unbiased, n=2000).
Outputs: dicts of raw metrics and skills; helpers to emulate the official protocol
         (10 % subsample of every stage, truth split in half, floor/ceiling per seed, >= 5 seeds).

Usage (python):
    from local_score import T2Replica
    rep = T2Replica(ref_X, ref_C, tgt_X, tgt_C, seeds=range(5))
    out = rep.score(pred_X, pred_C)          # -> {'raw': {...}, 'skill': {...}, 'headline': float}
"""
from __future__ import annotations
import sys, json
from pathlib import Path
import numpy as np

AR = Path(__file__).resolve().parents[2]
VECKIT = AR / "harness_v14" / "veckit_src"
sys.path.insert(0, str(VECKIT))
if str(Path(__file__).resolve().parents[1]) not in sys.path: sys.path.append(str(Path(__file__).resolve().parents[1]))
import workdir as W  # noqa: E402  (VEC_WORK_DIR write redirection; identity when unset)
from common.core_metrics import (de_score, de_direction, severity_slope, mmd_unbiased,   # noqa: E402
                                 variogram_score, skill, pseudobulk, de_genes, MIN_LFC)
from common.shape_metrics import d2_distance, occupancy_dice, scale_log_ratio, _canonicalise  # noqa: E402

SUBSAMPLE_FRAC = 0.10

T2_GROUPS = {"expression": ["de_score", "de_direction"], "distribution": ["mmd_u", "variogram"],
             "shape": ["d2_shape", "occupancy_dice", "scale_log_ratio"], "local": ["neighborhood_mmd"]}
T2_GROUP_W = {"expression": 25, "distribution": 25, "shape": 25, "local": 25}
T3_GROUPS = {"recovery": ["de_score"], "direction": ["de_direction"], "magnitude": ["severity_slope"],
             "distribution": ["mmd_u", "variogram"]}
T3_GROUP_W = {"recovery": 30, "direction": 25, "magnitude": 25, "distribution": 20}
LOWER_IS_BETTER = {"mmd_u", "variogram", "d2_shape", "neighborhood_mmd"}
# scale_log_ratio: distance to ceiling is |value - ceiling| (signed metric, ceiling ~0); skill() handles
# this via the generic d = ceiling - value with lower_is_better False only if value <= ceiling. Use abs.


def dense(X):
    import scipy.sparse as sp
    return X.toarray() if sp.issparse(X) else np.asarray(X)


def _knn_neighborhood_pb(X, coords, k=15):
    from sklearn.neighbors import NearestNeighbors
    _, idx = NearestNeighbors(n_neighbors=k).fit(coords).kneighbors(coords)
    return dense(X)[idx].mean(1)


def neighborhood_mmd(pred_X, pred_coords, true_X, true_coords, k=15, n=2000):
    """Verbatim logic of veckit 0.1.2 T2/metrics.py::neighborhood_mmd."""
    return mmd_unbiased(_knn_neighborhood_pb(pred_X, pred_coords, k),
                        _knn_neighborhood_pb(true_X, true_coords, k), n=n)


def t2_metrics(pred_X, pred_C, true_X, true_C, ref_X, seed=0):
    de = de_score(pred_X, true_X, ref_X)
    dice, vox = occupancy_dice(pred_C, true_C, seed=seed)
    return {"de_score": float(de["score"]), "de_direction": float(de_direction(pred_X, true_X, ref_X)),
            "mmd_u": float(mmd_unbiased(pred_X, true_X, seed=seed)),
            "variogram": float(variogram_score(pred_X, true_X, seed=seed)),
            "d2_shape": float(d2_distance(pred_C, true_C, seed=seed)),
            "occupancy_dice": float(dice), "scale_log_ratio": float(scale_log_ratio(pred_C, true_C)),
            "neighborhood_mmd": float(neighborhood_mmd(pred_X, pred_C, true_X, true_C)),
            "_dice_voxel_over_nn": float(vox), "_n_up": int(de["n_up"]), "_n_dn": int(de["n_dn"]),
            "_de_raw": float(de["raw"]), "_de_chance": float(de["chance"])}


def t3_metrics(pred_X, true_X, wt_X, seed=0):
    de = de_score(pred_X, true_X, wt_X)
    slope, r2 = severity_slope(pred_X, true_X, wt_X)
    return {"de_score": float(de["score"]), "de_direction": float(de_direction(pred_X, true_X, wt_X)),
            "severity_slope": float(slope), "mmd_u": float(mmd_unbiased(pred_X, true_X, seed=seed)),
            "variogram": float(variogram_score(pred_X, true_X, seed=seed)),
            "_slope_r2": float(r2) if r2 == r2 else None, "_n_up": int(de["n_up"]), "_n_dn": int(de["n_dn"]),
            "_de_raw": float(de["raw"]), "_de_chance": float(de["chance"])}


def metric_skill(name, value, floor, ceiling):
    if name == "scale_log_ratio" or name == "severity_slope":
        # signed metrics: distance is |value - ceiling|; floor distance |floor - ceiling|
        if not all(np.isfinite([value, floor, ceiling])): return float("nan")
        d_floor = abs(ceiling - floor); d = abs(value - ceiling)
        return float(min(d_floor / (d_floor + d), 1.0)) if d_floor > 1e-12 else float("nan")
    return skill(value, floor, ceiling, lower_is_better=name in LOWER_IS_BETTER)


def headline(skills, groups, group_w):
    tot = 0.0; wsum = 0.0
    for g, ms in groups.items():
        vals = [skills[m] for m in ms if m in skills and np.isfinite(skills[m])]
        if not vals: continue
        tot += group_w[g] * float(np.mean(vals)); wsum += group_w[g]
    return 100.0 * tot / wsum if wsum else float("nan")


class _Replica:
    """Emulates the official protocol: 10 % subsample of ref and target per seed, target split in half,
    half A = truth scored against, half B = ceiling submission, floor = ref subsample (copy_last) or wt."""
    task = None

    def __init__(self, ref_X, ref_C, tgt_X, tgt_C, seeds=range(5), frac=SUBSAMPLE_FRAC):
        self.ref_X, self.ref_C, self.tgt_X, self.tgt_C = dense(ref_X), ref_C, dense(tgt_X), tgt_C
        self.seeds = list(seeds); self.frac = frac
        self.splits = {}; self.anchors = {}
        for s in self.seeds:
            rng = np.random.default_rng(1000 + s)
            ri = rng.choice(len(self.ref_X), max(int(round(frac * len(self.ref_X))), 50), replace=False)
            ti = rng.choice(len(self.tgt_X), max(int(round(frac * len(self.tgt_X))), 50), replace=False)
            perm = rng.permutation(len(ti)); A = ti[perm[: len(ti) // 2]]; B = ti[perm[len(ti) // 2:]]
            self.splits[s] = (ri, A, B)
            fl = self._metrics(self.ref_X[ri], None if ref_C is None else ref_C[ri], s, ri, A)
            ce = self._metrics(self.tgt_X[B], None if tgt_C is None else tgt_C[B], s, ri, A)
            self.anchors[s] = {"floor": fl, "ceiling": ce}

    def _metrics(self, X, C, seed, ri, A):
        raise NotImplementedError

    def score(self, pred_X, pred_C=None, seeds=None):
        pred_X = dense(pred_X); rows = []
        for s in (seeds or self.seeds):
            ri, A, B = self.splits[s]
            raw = self._metrics(pred_X, pred_C, s, ri, A)
            sk = {m: metric_skill(m, raw[m], self.anchors[s]["floor"][m], self.anchors[s]["ceiling"][m])
                  for m in raw if not m.startswith("_")}
            rows.append({"seed": s, "raw": raw, "skill": sk,
                         "headline": headline(sk, self.GROUPS, self.GROUP_W)})
        keys = [k for k in rows[0]["raw"]]
        agg = {"raw_mean": {k: float(np.nanmean([r["raw"][k] for r in rows if r["raw"][k] is not None])) for k in keys},
               "skill_mean": {k: float(np.nanmean([r["skill"][k] for r in rows])) for k in rows[0]["skill"]},
               "skill_sd": {k: float(np.nanstd([r["skill"][k] for r in rows], ddof=1)) if len(rows) > 1 else 0.0 for k in rows[0]["skill"]},
               "headline_mean": float(np.mean([r["headline"] for r in rows])),
               "headline_sd": float(np.std([r["headline"] for r in rows], ddof=1)) if len(rows) > 1 else 0.0,
               "per_seed": rows}
        return agg

    def anchor_table(self):
        out = {}
        for m in self.anchors[self.seeds[0]]["floor"]:
            if m.startswith("_"): continue
            out[m] = {"floor": float(np.mean([self.anchors[s]["floor"][m] for s in self.seeds])),
                      "ceiling": float(np.mean([self.anchors[s]["ceiling"][m] for s in self.seeds]))}
        return out


class T2Replica(_Replica):
    GROUPS, GROUP_W = T2_GROUPS, T2_GROUP_W

    def _metrics(self, X, C, seed, ri, A):
        return t2_metrics(X, C, self.tgt_X[A], self.tgt_C[A], self.ref_X[ri], seed=seed)


class T3Replica(_Replica):
    """ref = matched WT (floor = wt_identity = WT subsample), target = KO."""
    GROUPS, GROUP_W = T3_GROUPS, T3_GROUP_W

    def _metrics(self, X, C, seed, ri, A):
        return t3_metrics(X, self.tgt_X[A], self.ref_X[ri], seed=seed)


def dump(obj, path):
    path = W.out(path); Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, default=float))
