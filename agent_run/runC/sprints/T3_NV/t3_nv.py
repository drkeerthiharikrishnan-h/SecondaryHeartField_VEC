"""T3 lane "NV" (natural variation), sprint T3 NV, 22 Nov 2026.

A knockout response template built from wild-type scRNA-seq natural variation only:
inside each atlas cell state, cells low in the target gene stand in for loss of the gene; the depth-controlled
low-minus-high difference on the 500 panel genes is the template. No knockout data enter the direction of a template;
the size (one L2 norm) is borrowed from another gene's knockout and set by `size_factor`.

Pure functions, numpy / scipy / anndata only. No score access. Every random choice is seeded. Outputs are float32.
Application ends in `lanes.t3_delta.apply_delta_frac` (harness_v18).
"""
from __future__ import annotations
import numpy as np, scipy.sparse as sp, anndata as ad
from scipy.optimize import brentq

# ---------------------------------------------------------------------------------------------- compartment label sets
# Cardiac compartment = cardiac and pharyngeal-mesoderm lineages (incl. endocardium / embryonic endothelium, pericardium,
# proepicardium, juxta-cardiac field), defined by name before any score was seen. "Other" = every remaining label.
CARD_ATLAS = {
    "E8.5": {"pSHF", "aSHF", "OFT/RV-CM", "RV-CM", "LV-CM", "AVC-CM", "IFT-CM", "SV-CM", "JCF", "Pericardium", "Endothelium"},
    "E9.5": {"pSHF", "aSHF", "pPHM", "aPHM", "OFT/RV-CM", "V-CM", "AVC-CM", "IFT-CM", "SV-CM", "Endocardium", "Pericardium",
             "Proepicardium", "BEC"},
}
# E8.75 MERFISH: lanes.t3_delta.CARD_WT (used as is). E9.5 MERFISH wild type:
CARD_E95_MERFISH = {"V-CM", "A-CM", "OFT-CM", "SV-CM", "Peri", "Proepi", "Dorsal-PAM", "Lateral-PAM", "aPHM", "pPHM", "DMP",
                    "Chamber-Endo", "Cush-EndoMT-Endo", "early-VEC", "Great Artery Endoth", "BEC"}
# E9.5 Mab21l2 knockout labels (direction statistics only; never enter a template):
CARD_MAB_KO = {"vCM", "OFT/RV-CM", "SV-CM", "Endocardium", "Endothelium", "Pericardium", "Proepicardium", "DPM", "LPM"}


# ---------------------------------------------------------------------------------------------- atlas expression
def atlas_expression(C, atlas_genes, panel, target):
    """log1p(CP10K) of exact counts; size factor = total counts over ALL atlas genes.
    Returns Xp (n x len(panel), float64; columns of panel genes absent from the atlas are 0 and flagged),
    x_t (n,) target log1p CP10K, c_t (n,) target raw counts, total (n,), missing (list of panel genes absent)."""
    C = sp.csr_matrix(C); total = np.asarray(C.sum(1)).ravel().astype(np.float64)
    pos = {g: i for i, g in enumerate(map(str, atlas_genes))}
    idx = [pos.get(g, -1) for g in panel]; missing = [g for g, i in zip(panel, idx) if i < 0]
    cols = [i for i in idx if i >= 0]
    sub = C[:, cols].toarray().astype(np.float64)
    Xp = np.zeros((C.shape[0], len(panel)))
    Xp[:, [j for j, i in enumerate(idx) if i >= 0]] = np.log1p(sub / total[:, None] * 1e4)
    c_t = C[:, pos[target]].toarray().ravel().astype(np.float64)
    x_t = np.log1p(c_t / total * 1e4)
    return Xp, x_t, c_t, total, missing


def gene_stats(C):
    """Per-gene detection rate (count > 0) and mean log1p(CP10K) over all cells of an atlas (for control matching)."""
    C = sp.csr_matrix(C, dtype=np.float64); total = np.asarray(C.sum(1)).ravel()
    det = np.asarray((C > 0).mean(0)).ravel()
    L = sp.diags(1e4 / total) @ C; L = L.tocsr(); L.data = np.log1p(L.data)
    return det, np.asarray(L.mean(0)).ravel()


def draw_controls(atlas_genes, det, mlog, target, n=20, tol=0.20, seed=1):
    """n control genes, default_rng(seed), from atlas genes (atlas order) whose detection rate and mean log1p(CP10K) are both within
    +/- tol (relative) of the target's; the target is excluded."""
    g = np.asarray(atlas_genes).astype(str); t = int(np.where(g == target)[0][0])
    ok = (np.abs(det - det[t]) <= tol * det[t]) & (np.abs(mlog - mlog[t]) <= tol * mlog[t]); ok[t] = False
    cand = np.where(ok)[0]
    pick = np.random.default_rng(seed).choice(cand, size=min(n, len(cand)), replace=False)
    return [str(x) for x in g[pick]], int(len(cand))


# ---------------------------------------------------------------------------------------------- templates
def nv_state_deltas(Xp, x_t, c_t, total, celltype, own_index=None, keep_own=False, min_cells=150, min_detect=0.10,
                    n_bins=5, q=1 / 3, zero_frac=2 / 3, seed=0):
    """Per atlas state: depth-controlled low-minus-high difference on the panel genes.
    A state is used if n >= min_cells and the target has a non-zero count in >= min_detect of its cells.
    Inside a state: cells sorted by total counts (stable sort) and split into n_bins equal-size bins (np.array_split).
    Inside a bin: if more than zero_frac of the cells have zero target counts, low = zero cells, high = non-zero cells;
    else cells ranked by target log1p(CP10K), ties broken by a random key (default_rng(seed), drawn once per state), low = bottom
    floor(q * n_bin) cells, high = top floor(q * n_bin). Bin delta = mean(low) - mean(high); state delta = mean over bins.
    A bin with an empty low or high group is skipped (counted in 'bins_skipped').
    own_index: panel position of the target (entry set to 0 unless keep_own). Returns {state: dict(delta, n, detect, ...)}."""
    ct = np.asarray(celltype).astype(str); out = {}
    for s in sorted(np.unique(ct)):
        ii = np.where(ct == s)[0]; n = len(ii); det = float((c_t[ii] > 0).mean())
        rec = dict(n=n, detect=det, used=bool(n >= min_cells and det >= min_detect), bins_skipped=0, bins_zero_rule=0)
        if rec["used"]:
            key = np.random.default_rng(seed).random(n)
            order = np.argsort(total[ii], kind="stable"); ds = []
            for b in np.array_split(order, n_bins):
                xb = x_t[ii][b]; zb = c_t[ii][b] == 0
                if zb.sum() > zero_frac * len(b):
                    lo, hi = b[zb], b[~zb]; rec["bins_zero_rule"] += 1
                else:
                    k = int(np.floor(q * len(b))); r = b[np.lexsort((key[b], xb))]
                    lo, hi = r[:k], r[len(r) - k:] if k > 0 else r[:0]
                if len(lo) == 0 or len(hi) == 0: rec["bins_skipped"] += 1; continue
                ds.append(Xp[ii][lo].mean(0) - Xp[ii][hi].mean(0))
            d = np.mean(ds, 0) if ds else np.zeros(Xp.shape[1])
            if own_index is not None and not keep_own: d = d.copy(); d[own_index] = 0.0
            rec["delta"] = d
        out[s] = rec
    return out


def nv_template(state_deltas, card_states, compartments=True):
    """Compartment deltas = cell-number-weighted mean of the used states' deltas inside each compartment (zero if none used).
    compartments=False (S1): one global delta = weighted mean over all used states, returned as both 'card' and 'other'.
    Returns dict(card, other, global, used_card, used_other) with float32 vectors."""
    used = {s: r for s, r in state_deltas.items() if r["used"]}
    G = len(next(iter(used.values()))["delta"]) if used else None

    def wmean(names):
        if not names: return np.zeros(G, np.float32) if G else None
        w = np.array([used[s]["n"] for s in names], float)
        return (np.sum([used[s]["delta"] * wi for s, wi in zip(names, w)], 0) / w.sum()).astype(np.float32)
    uc = [s for s in used if s in card_states]; uo = [s for s in used if s not in card_states]
    glob = wmean(uc + uo)
    if not compartments: return dict(card=glob, other=glob, global_=glob, used_card=uc, used_other=uo)
    return dict(card=wmean(uc), other=wmean(uo), global_=glob, used_card=uc, used_other=uo)


# ---------------------------------------------------------------------------------------------- size and build
def _dense(a):
    return (a.X.toarray() if sp.issparse(a.X) else np.asarray(a.X)).astype(np.float32)


def wt_subsample_X(wt, n_cells=7000, seed=0):
    """The wild-type subsample apply_delta_frac draws (same RNG call), as dense float32, and the indices."""
    rng = np.random.default_rng(seed); n = min(n_cells, wt.n_obs); s = np.sort(rng.choice(wt.n_obs, n, replace=False))
    return _dense(wt)[s], s


def realised_shift(built, wt, n_cells=7000, seed=0):
    """Pseudobulk of the built file minus pseudobulk of the same wild-type subsample (all cells, panel genes)."""
    Xw, _ = wt_subsample_X(wt, n_cells, seed)
    return (_dense(built).astype(np.float64).mean(0) - Xw.astype(np.float64).mean(0))


def build_nv_file(wt, d_other, d_card, scale, m=3.0, frac=0.3, n_cells=7000, seed=0, wt_card=None, compartments=True):
    """Apply scale * template with lanes.t3_delta.apply_delta_frac on the board's wild-type reference."""
    from lanes import t3_delta as T
    wt_card = T.CARD_WT if wt_card is None else wt_card
    do = (float(scale) * np.asarray(d_other, np.float64)).astype(np.float32)
    dc = None if not compartments else (float(scale) * np.asarray(d_card, np.float64)).astype(np.float32)
    out = T.apply_delta_frac(wt, delta=do, delta_card=dc, m=m, frac=frac, n_cells=n_cells, seed=seed, wt_card=wt_card)
    out.uns["t3_nv"] = {"scale": float(scale)}
    return out


def size_factor(wt, d_other, d_card, target_norm, m=3.0, frac=0.3, n_cells=7000, seed=0, wt_card=None, compartments=True):
    """One common factor c >= 0 so that ||realised_shift(build_nv_file(..., c))||_2 == target_norm (brentq, xtol 1e-12).
    Returns (c, realised_norm). A zero template returns (0.0, 0.0)."""
    def f(c):
        return float(np.linalg.norm(realised_shift(build_nv_file(wt, d_other, d_card, c, m, frac, n_cells, seed, wt_card, compartments),
                                                   wt, n_cells, seed))) - target_norm
    if np.linalg.norm(d_other) == 0 and (d_card is None or np.linalg.norm(d_card) == 0): return 0.0, 0.0
    hi = 1.0
    while f(hi) < 0:
        hi *= 2.0
        if hi > 1e6: raise RuntimeError("size_factor: no bracket")
    c = brentq(f, 0.0, hi, xtol=1e-12, rtol=1e-12, maxiter=200)
    return float(c), float(f(c) + target_norm)


def pseudobulk_norm_shift(ko, wt):
    """L2 norm of pseudobulk(KO) - pseudobulk(WT) over the panel (all cells)."""
    return float(np.linalg.norm(_dense(ko).astype(np.float64).mean(0) - _dense(wt).astype(np.float64).mean(0)))
