"""T2 embryo lane -- real-cell bracket scaffold with occupancy consolidation (harness_v15).

Builds an interpolated embryo prediction between two bracketing stages (lo < target < hi):

  * SIZE   : RMS radius log-interpolated between the brackets at t_frac (scale_log_ratio).
  * SHAPE  : voxel-occupancy set chosen on the official 16^3 canonical grid (common/shape_metrics.py) from the
             truth-half emulation of the bracket clouds -- a voxel is kept when the (weighted) probability
             that a random truth half occupies it exceeds `t_occ` (Dice-optimal rule: include iff
             P(occupied) > Dice/2).  Output cells are placed at those voxels (voxel centres +/- `spread`
             edge, or real primary-bracket cells inside them), n_cells allocated by mixture density, so that
             the prediction's own occupancy is deterministic and free of the single-cell boundary voxels that
             cap the half-vs-half ceiling (occupancy_dice).
  * EXPRESSION : each output cell takes the expression of the nearest primary-bracket cell (canonical
             coordinates), mixed in log space with that cell's nearest-state partner in the other bracket
             (same celltype when available) with weight `w_expr`.

Why: occupancy_dice is computed after _match_n (both clouds cut to min(n_pred, n_truth_half)) and an
independent canonicalisation (centre, PCA, RMS scale) on a 16-voxel grid spanning +/-3 RMS radii, i.e. a
voxel edge of 0.375 RMS radii.  The embryo spans only ~+/-1.2 RMS radii, so a 583-cell truth half occupies
~150 voxels with 25-45 single-cell boundary voxels -> half-vs-half Dice ~0.77-0.80.  A prediction whose
583 cells deterministically occupy the voxels with P(occupied) > ~0.4 scores above that ceiling when its
shape matches the truth's (measured: E7.5 oracle 0.826 vs local ceiling 0.800; E7.25 oracle on E2 0.90 vs
0.872).  See AR/prelock_v15/t2_embryo_REPORT.md.

Inputs : stage .h5ad files (X log-normalised, obs['celltype'], obsm['spatial_3D']); gene panel list.
Outputs: AnnData (n_cells x len(panel)), X float32 dense, obs['celltype'], obsm['spatial_3D'] float32 microns.

CLI:
  python -m lanes.t2_embryo build --lo AR/data_p3/E7.5.h5ad --hi AR/data_t2/E8.0.h5ad --t-frac 0.5 \
        --panel AR/docs_p3/T2__embryo__test_interp.genes.txt --n-cells 1000 --out pred.h5ad [--n-half 1000]
        [--coords lo|hi|mix] [--mix-weights 0.5 0.5] [--mode centre|real|plain] [--t-occ 0.4] [--spread 0.25]
        [--w-expr 0.5] [--seed 0] [--expr-pick voxel|nearest]
"""
from __future__ import annotations
import argparse, sys
from pathlib import Path
import numpy as np
import scipy.sparse as sp

HERE = Path(__file__).resolve().parent
AR = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "veckit_pin"))   # harness_v16 pin (E3; identical to harness_v15 pin)
if str(HERE.parent) not in sys.path: sys.path.append(str(HERE.parent))
import workdir as W  # noqa: E402  (VEC_WORK_DIR write redirection; identity when unset)
from common.shape_metrics import _PROPER_FLIPS   # noqa: E402  (pinned flips, det=+1)

N_GRID, EXTENT = 16, 3.0
EDGE = 2 * EXTENT / N_GRID


# ------------------------------------------------------------------------------------------------ geometry
def canon_full(Cc):
    """Centre, PCA-rotate, RMS-scale (exactly common.shape_metrics._canonicalise) and also return (mu, Vt, rms)."""
    Cc = np.asarray(Cc, float); mu = Cc.mean(0); X = Cc - mu
    rms = float(np.sqrt((X ** 2).sum(1).mean()))
    _, _, Vt = np.linalg.svd(X - X.mean(0), full_matrices=False)
    return (X @ Vt.T) / rms, mu, Vt, rms


def vox_ids(Z):
    v = np.floor((np.clip(Z, -EXTENT, EXTENT - 1e-9) + EXTENT) / (2 * EXTENT) * N_GRID).astype(int)
    return v[:, 0] * N_GRID * N_GRID + v[:, 1] * N_GRID + v[:, 2]


def vox_centres(ids):
    ijk = np.stack([ids // (N_GRID * N_GRID), (ids // N_GRID) % N_GRID, ids % N_GRID], 1)
    return -EXTENT + (ijk + 0.5) * EDGE


def _vox_set(Z): return set(np.unique(vox_ids(Z)).tolist())


def align_flip(Za, Zb):
    """Flip Zb (det=+1 sign combinations only) to maximise voxel Dice with Za. Returns (Zb_flipped, dice)."""
    oa = _vox_set(Za); best = None
    for f in _PROPER_FLIPS:
        ob = _vox_set(Zb * np.asarray(f, float)); d = 2 * len(oa & ob) / (len(oa) + len(ob))
        if best is None or d > best[0]: best = (d, f)
    return Zb * np.asarray(best[1], float), best[0]


def half_freq(Z_full, n_half, n_sim=200, seed=0):
    """Truth-half emulation: frequency with which random n_half-cell halves of a canonical cloud, each
    re-canonicalised in ITS OWN frame (sign-aligned to the full frame), occupy every voxel; plus mean cell
    fraction per voxel.  Frame jitter and PCA-axis swaps of small halves are thereby included."""
    rng = np.random.default_rng(seed); _, _, Vt_full, _ = canon_full(Z_full)
    freq = np.zeros(N_GRID ** 3); dens = np.zeros(N_GRID ** 3)
    for _ in range(n_sim):
        idx = rng.choice(len(Z_full), n_half, replace=False)
        Zh, _, Vth, _ = canon_full(Z_full[idx])
        sgn = np.sign(np.sum(Vth * Vt_full, axis=1)); sgn[sgn == 0] = 1; Zh = Zh * sgn
        u, c = np.unique(vox_ids(Zh), return_counts=True); freq[u] += 1; dens[u] += c / n_half
    return freq / n_sim, dens / n_sim


def allocate(w, n_out, m_min=1):
    """Integer counts per voxel >= m_min (lowered if n_vox*m_min > n_out), ~proportional to w, summing to n_out."""
    w = np.asarray(w, float); nv = len(w); m_min = int(min(m_min, max(1, n_out // nv)))
    alloc = np.maximum(m_min, np.round(w / w.sum() * n_out)).astype(int)
    diff = n_out - alloc.sum(); order = np.argsort(-w); i = 0
    while diff != 0 and i < 10 ** 6:
        j = order[i % nv]
        if diff > 0: alloc[j] += 1; diff -= 1
        elif alloc[j] > m_min: alloc[j] -= 1; diff += 1
        i += 1
    return alloc


def occupancy_mixture(clouds, weights, n_half, n_sim=200, seed=0):
    """Weighted truth-half occupancy frequency / density over the canonical grid for a list of micron clouds.
    clouds[0] defines the frame; the others are sign-aligned to it.  Returns (freq, dens, Z0, frame0, flip_dice)."""
    Z0, mu0, Vt0, rms0 = canon_full(clouds[0])
    Zs, fd = [Z0], []
    for c in clouds[1:]:
        Zb, d = align_flip(Z0, canon_full(c)[0]); Zs.append(Zb); fd.append(d)
    w = np.asarray(weights, float); w = w / w.sum()
    freq = np.zeros(N_GRID ** 3); dens = np.zeros(N_GRID ** 3)
    for Z, wi in zip(Zs, w):
        f, d = half_freq(Z, n_half, n_sim, seed); freq += wi * f; dens += wi * d
    return freq, dens, Z0, (mu0, Vt0, rms0), fd


def consolidated_coords(clouds, weights, n_cells, n_half, t_occ=0.4, mode="centre", spread=0.25, m_min=1,
                        n_sim=200, seed=0, expr_pick="voxel"):
    """Canonical-unit coordinates (n_cells x 3) occupying the Dice-optimal voxel set, plus the index of the
    primary-cloud cell nearest to each output cell (for expression transfer) and diagnostics."""
    rng = np.random.default_rng(seed)
    freq, dens, Z0, frame0, fd = occupancy_mixture(clouds, weights, n_half, n_sim, seed)
    S = np.where(freq > t_occ)[0]
    wS = np.maximum(dens[S], 1e-4)
    alloc = allocate(wS, n_cells, m_min)
    ids0 = vox_ids(Z0)
    if mode == "centre":
        P = np.repeat(vox_centres(S), alloc, axis=0) + rng.uniform(-spread, spread, size=(alloc.sum(), 3)) * EDGE
    elif mode == "real":
        parts = []
        for v, k, cen in zip(S, alloc, vox_centres(S)):
            members = np.where(ids0 == v)[0]
            if len(members) == 0: parts.append(cen + rng.uniform(-spread, spread, size=(k, 3)) * EDGE)
            else: parts.append(Z0[rng.choice(members, k, replace=k > len(members))])
        P = np.vstack(parts)
    else:
        raise ValueError(mode)
    from sklearn.neighbors import NearestNeighbors
    src = NearestNeighbors(n_neighbors=1).fit(Z0).kneighbors(P)[1][:, 0]
    if expr_pick == "voxel":      # a random distinct primary cell of the same voxel (expression diversity), nearest if the voxel is empty
        idsP = vox_ids(P)
        for v in np.unique(idsP):
            members = np.where(ids0 == v)[0]; outs = np.where(idsP == v)[0]
            if len(members): src[outs] = rng.choice(members, len(outs), replace=len(outs) > len(members))
    info = {"n_vox_S": int(len(S)), "n_vox_primary_full": int(len(np.unique(ids0))), "flip_dice_vs_primary": fd,
            "m_min_eff": int(alloc.min()), "t_occ": t_occ, "mode": mode, "spread": spread, "n_half": int(n_half),
            "expr_pick": expr_pick, "n_distinct_expr_sources": int(len(np.unique(src)))}
    return P, src, info


def plain_coords(cloud, n_cells, seed=0):
    rng = np.random.default_rng(seed); Z0, *_ = canon_full(cloud)
    idx = rng.choice(len(cloud), n_cells, replace=n_cells > len(cloud))
    return Z0[idx], idx, {"mode": "plain"}


def plainmix_coords(clouds, weights, n_cells, seed=0):
    """B1 (29 Oct 2026): real cells from BOTH brackets, no consolidation. clouds[0] is the frame; the other cloud is
    sign-aligned to it (align_flip); round(n*w0) cells come from clouds[0], the rest from clouds[1]. Returns canonical
    coords, per-cell (cloud index, cell index) and info."""
    rng = np.random.default_rng(seed)
    Z0, *_ = canon_full(clouds[0]); Z1, d = align_flip(Z0, canon_full(clouds[1])[0])
    w = np.asarray(weights, float); w = w / w.sum(); n0 = int(round(n_cells * w[0])); n1 = n_cells - n0
    i0 = rng.choice(len(Z0), n0, replace=n0 > len(Z0)); i1 = rng.choice(len(Z1), n1, replace=n1 > len(Z1))
    P = np.vstack([Z0[i0], Z1[i1]]); src_cloud = np.r_[np.zeros(n0, int), np.ones(n1, int)]; src_idx = np.r_[i0, i1]
    return P, (src_cloud, src_idx), {"mode": "plainmix", "n_from_primary": n0, "n_from_other": n1, "flip_dice_vs_primary": [d]}


def xy_rescale(C, xy_target):
    """B2 aspect model (29 Oct 2026): keep the sectioning axis (column 2, z) and scale x,y so that sd_xy = sqrt(sd_x^2+sd_y^2)
    equals xy_target microns. xy_target None -> unchanged."""
    if xy_target is None: return np.asarray(C, float)
    C = np.asarray(C, float).copy(); sd = C[:, :2].std(0); s = float(xy_target) / float(np.sqrt((sd ** 2).sum()))
    C[:, :2] = C[:, :2].mean(0) + (C[:, :2] - C[:, :2].mean(0)) * s
    return C


def sd_xy(C): sd = np.asarray(C, float)[:, :2].std(0); return float(np.sqrt((sd ** 2).sum()))


def realmix_coords(clouds, weights, n_cells, n_half, t_occ=0.4, m_min=1, n_sim=200, seed=0, cell_mix=(0.5, 0.5)):
    """Hybrid (29 Oct 2026, Sprint 2): the Dice-optimal voxel set S of the occupancy MIXTURE (weights) as in consolidated_coords,
    filled with REAL cells of BOTH brackets that lie inside each kept voxel (both clouds in the primary's aligned canonical frame).
    Within a voxel, cells are drawn from cloud c with probability proportional to cell_mix[c] x (cloud c has members there); a voxel
    with no real member in either cloud gets its centre. Returns canonical coords, (src_cloud, src_idx), info."""
    rng = np.random.default_rng(seed)
    freq, dens, Z0, frame0, fd = occupancy_mixture(clouds, weights, n_half, n_sim, seed)
    Z1, _ = align_flip(Z0, canon_full(clouds[1])[0])
    S = np.where(freq > t_occ)[0]; wS = np.maximum(dens[S], 1e-4); alloc = allocate(wS, n_cells, m_min)
    ids = [vox_ids(Z0), vox_ids(Z1)]; Zs = [Z0, Z1]; cm = np.asarray(cell_mix, float)
    P, sc_, si_ = [], [], []
    for v, k, cen in zip(S, alloc, vox_centres(S)):
        mem = [np.where(ids[c] == v)[0] for c in (0, 1)]
        avail = np.array([cm[c] * (len(mem[c]) > 0) for c in (0, 1)])
        if avail.sum() == 0:
            P.append(cen + rng.uniform(-0.25, 0.25, size=(k, 3)) * EDGE); sc_.append(np.zeros(k, int)); si_.append(np.full(k, -1)); continue
        pc = avail / avail.sum(); which = rng.choice(2, k, p=pc)
        for c in (0, 1):
            kk = int((which == c).sum())
            if kk == 0: continue
            pick = rng.choice(mem[c], kk, replace=kk > len(mem[c])); P.append(Zs[c][pick]); sc_.append(np.full(kk, c)); si_.append(pick)
    P = np.vstack(P); src_cloud = np.concatenate(sc_); src_idx = np.concatenate(si_)
    # cells at voxel centres (no member) take the nearest primary cell's expression
    miss = src_idx < 0
    if miss.any():
        from sklearn.neighbors import NearestNeighbors
        src_idx[miss] = NearestNeighbors(n_neighbors=1).fit(Z0).kneighbors(P[miss])[1][:, 0]; src_cloud[miss] = 0
    info = {"mode": "realmix", "n_vox_S": int(len(S)), "n_from_primary": int((src_cloud == 0).sum()), "n_from_other": int((src_cloud == 1).sum()),
            "n_centre_fallback": int(miss.sum()), "flip_dice_vs_primary": fd, "t_occ": t_occ, "n_half": int(n_half), "cell_mix": list(cm)}
    return P, (src_cloud, src_idx), info


def to_microns(P_canon, rms_target):
    """Re-canonicalise (so the prediction's own PCA frame is the identity up to signs) and scale to rms_target."""
    Z, *_ = canon_full(P_canon); return (Z * rms_target).astype(np.float32)


def log_interp(a, b, t): return float(np.exp((1 - t) * np.log(a) + t * np.log(b)))


# ------------------------------------------------------------------------------------------------ expression
def load_stage(path, panel):
    import anndata as ad
    a = ad.read_h5ad(path)
    missing = [g for g in panel if g not in set(map(str, a.var_names))]
    if missing: raise KeyError(f"{path}: panel genes missing: {missing[:5]} (+{max(len(missing)-5,0)})")
    X = a[:, list(panel)].X
    X = (X.toarray() if sp.issparse(X) else np.asarray(X)).astype(np.float32)
    ct = np.asarray(a.obs["celltype"]).astype(str) if "celltype" in a.obs else np.array(["NA"] * a.n_obs)
    C = np.asarray(a.obsm["spatial_3D"], float)[:, :3]
    return {"X": X, "C": C, "ct": ct, "n": a.n_obs, "path": str(path)}


def nearest_state_partner(Xp, ctp, Xo, cto, n_pcs=30, seed=0):
    """For each primary cell, index of its nearest other-bracket cell in a PCA space fitted on the pooled
    expression; restricted to the same celltype label when that label exists in the other bracket."""
    from sklearn.decomposition import PCA
    from sklearn.neighbors import NearestNeighbors
    pca = PCA(n_components=min(n_pcs, Xp.shape[1] - 1), random_state=seed).fit(np.vstack([Xp, Xo]))
    Pp, Po = pca.transform(Xp), pca.transform(Xo)
    partner = np.empty(len(Xp), int)
    glob = NearestNeighbors(n_neighbors=1).fit(Po)
    done = np.zeros(len(Xp), bool)
    for lab in np.unique(ctp):
        mp = np.where(ctp == lab)[0]; mo = np.where(cto == lab)[0]
        if len(mo) == 0: continue
        nn = NearestNeighbors(n_neighbors=1).fit(Po[mo]); partner[mp] = mo[nn.kneighbors(Pp[mp])[1][:, 0]]; done[mp] = True
    rest = np.where(~done)[0]
    if len(rest): partner[rest] = glob.kneighbors(Pp[rest])[1][:, 0]
    return partner, float(done.mean())


# ------------------------------------------------------------------------------------------------ builder
def build_E(lo_path, hi_path, t_frac, panel_genes, n_cells, n_half=None, coords="lo", mix_weights=None,
            mode="centre", t_occ=0.4, spread=0.25, m_min=1, w_expr=None, n_sim=200, seed=0, stages=None,
            expr_pick="voxel", xy_target=None, cell_mix=(0.5, 0.5)):
    """Bracket scaffold prediction for the stage at fraction t_frac between lo and hi.

    coords      : 'lo' | 'hi' (primary cloud = that bracket; the other enters the occupancy mixture with
                  weight mix_weights[1]) ; mix_weights default (1, 0) = primary only.
    n_half      : truth-half cell count assumed by the consolidation (default n_cells).
    mode        : 'centre' (voxel centres +/- spread) | 'real' (real primary cells inside kept voxels) | 'plain'
                  (random real primary cells, no consolidation) | 'plainmix' (real cells of BOTH brackets in the
                  primary's canonical frame, split by mix_weights, no consolidation; B1 29 Oct 2026) | 'realmix' (Dice-optimal voxel set of
                  the occupancy mixture filled with real cells of both brackets, drawn per voxel with cell_mix; Sprint 2 hybrid).
    xy_target   : None | float microns | 'logmid' -- B2 aspect model: every cloud keeps its z (sectioning) extent and
                  has x,y rescaled so sd_xy = xy_target ('logmid' = exp(mean(log sd_xy(lo), log sd_xy(hi)))).
    expr_pick   : 'voxel' (random distinct primary cell of the same voxel) | 'nearest' (nearest primary cell).
    w_expr      : log-space mixing weight toward the other bracket's nearest-state partner (default t_frac
                  when coords='lo', 1 - t_frac when coords='hi').
    Returns (AnnData, info).  `stages` may carry pre-loaded load_stage() dicts keyed by (path, panel sha16).
    """
    import anndata as ad, pandas as pd
    panel = [str(g) for g in panel_genes]
    stages = {} if stages is None else stages
    import hashlib
    pk = hashlib.sha256("\n".join(panel).encode()).hexdigest()[:16]
    for p in (lo_path, hi_path):
        if (str(p), pk) not in stages: stages[(str(p), pk)] = load_stage(p, panel)
    lo, hi = stages[(str(lo_path), pk)], stages[(str(hi_path), pk)]
    prim, other = (lo, hi) if coords == "lo" else (hi, lo)
    if w_expr is None: w_expr = float(t_frac if coords == "lo" else 1 - t_frac)
    if mix_weights is None: mix_weights = (1.0, 0.0)
    n_half = int(n_cells if n_half is None else n_half)
    rms_lo, rms_hi = canon_full(lo["C"])[3], canon_full(hi["C"])[3]
    rms_target = log_interp(rms_lo, rms_hi, t_frac)
    if xy_target == "logmid": xy_target = log_interp(sd_xy(lo["C"]), sd_xy(hi["C"]), t_frac)
    Cp, Co = xy_rescale(prim["C"], xy_target), xy_rescale(other["C"], xy_target)
    clouds = [Cp] + ([Co] if mix_weights[1] > 0 else [])
    if mode in ("plainmix", "realmix"):
        if mode == "plainmix": P, (src_cloud, src_idx), info = plainmix_coords([Cp, Co], list(mix_weights), n_cells, seed)
        else: P, (src_cloud, src_idx), info = realmix_coords([Cp, Co], list(mix_weights), n_cells, n_half, t_occ, m_min, n_sim, seed, cell_mix)
        Cout = to_microns(P, rms_target)
        pa, _ = nearest_state_partner(prim["X"], prim["ct"], other["X"], other["ct"], seed=seed)      # primary -> other
        pb, _ = nearest_state_partner(other["X"], other["ct"], prim["X"], prim["ct"], seed=seed)      # other -> primary
        wp = w_expr; wo = 1.0 - w_expr                                                                 # weight toward the OTHER bracket, per source cloud
        Xa = (1 - wp) * prim["X"][src_idx[src_cloud == 0]] + wp * other["X"][pa[src_idx[src_cloud == 0]]]
        Xb = (1 - wo) * other["X"][src_idx[src_cloud == 1]] + wo * prim["X"][pb[src_idx[src_cloud == 1]]]
        X = np.clip(np.vstack([Xa, Xb]), 0, None).astype(np.float32)
        ct = np.r_[prim["ct"][src_idx[src_cloud == 0]], other["ct"][src_idx[src_cloud == 1]]]
        a = ad.AnnData(X=X, obs=pd.DataFrame({"celltype": ct}, index=[f"c{i}" for i in range(len(X))]), var=pd.DataFrame(index=panel))
        a.obsm["spatial_3D"] = Cout
        info.update({"n_cells": int(len(X)), "rms_lo": rms_lo, "rms_hi": rms_hi, "rms_target": rms_target, "t_frac": t_frac, "coords": coords,
                     "mix_weights": list(mix_weights), "w_expr": w_expr, "seed": seed, "lo": lo["path"], "hi": hi["path"], "xy_target": xy_target,
                     "sd_xy_lo": sd_xy(lo["C"]), "sd_xy_hi": sd_xy(hi["C"])})
        return a, info
    if mode == "plain":
        P, src, info = plain_coords(Cp, n_cells, seed)
    else:
        P, src, info = consolidated_coords(clouds, list(mix_weights)[:len(clouds)], n_cells, n_half, t_occ, mode, spread, m_min, n_sim, seed, expr_pick)
    Cout = to_microns(P, rms_target)
    # expression: primary cell nearest to each output position, mixed with its nearest-state partner
    X = prim["X"][src].copy()
    if w_expr > 0:
        partner, frac_ct = nearest_state_partner(prim["X"], prim["ct"], other["X"], other["ct"], seed=seed)
        X = ((1 - w_expr) * X + w_expr * other["X"][partner[src]]).astype(np.float32)
        info["partner_same_celltype_frac"] = frac_ct
    X = np.clip(X, 0, None).astype(np.float32)
    a = ad.AnnData(X=X, obs=pd.DataFrame({"celltype": prim["ct"][src]}, index=[f"c{i}" for i in range(len(X))]),
                   var=pd.DataFrame(index=panel))
    a.obsm["spatial_3D"] = Cout
    info.update({"n_cells": int(len(X)), "rms_lo": rms_lo, "rms_hi": rms_hi, "rms_target": rms_target, "t_frac": t_frac,
                 "coords": coords, "mix_weights": list(mix_weights), "w_expr": w_expr, "seed": seed, "lo": lo["path"], "hi": hi["path"],
                 "xy_target": xy_target, "sd_xy_lo": sd_xy(lo["C"]), "sd_xy_hi": sd_xy(hi["C"])})
    return a, info


def read_genes(path): return [l for l in open(path, encoding="utf-8").read().split("\n") if l != ""]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--lo", required=True); b.add_argument("--hi", required=True); b.add_argument("--t-frac", type=float, required=True)
    b.add_argument("--panel", required=True); b.add_argument("--n-cells", type=int, required=True); b.add_argument("--out", required=True)
    b.add_argument("--n-half", type=int); b.add_argument("--coords", default="lo", choices=["lo", "hi"])
    b.add_argument("--mix-weights", type=float, nargs=2, default=[1.0, 0.0]); b.add_argument("--mode", default="centre", choices=["centre", "real", "plain", "plainmix", "realmix"])
    b.add_argument("--t-occ", type=float, default=0.4); b.add_argument("--spread", type=float, default=0.25); b.add_argument("--m-min", type=int, default=1)
    b.add_argument("--w-expr", type=float); b.add_argument("--seed", type=int, default=0); b.add_argument("--expr-pick", default="voxel", choices=["voxel", "nearest"]); b.add_argument("--xy-target", default=None); b.add_argument("--cell-mix", type=float, nargs=2, default=[0.5, 0.5])
    args = ap.parse_args(argv)
    if args.cmd == "build":
        import json
        a, info = build_E(args.lo, args.hi, args.t_frac, read_genes(args.panel), args.n_cells, n_half=args.n_half, coords=args.coords,
                          mix_weights=tuple(args.mix_weights), mode=args.mode, t_occ=args.t_occ, spread=args.spread, m_min=args.m_min,
                          w_expr=args.w_expr, seed=args.seed, expr_pick=args.expr_pick,
                          xy_target=(None if args.xy_target is None else (args.xy_target if args.xy_target == "logmid" else float(args.xy_target))), cell_mix=tuple(args.cell_mix))
        a.write_h5ad(W.mkparent(args.out)); print(json.dumps(info, indent=1, default=float))


if __name__ == "__main__":
    main()
