"""T1 lane (harness_v15): real-cell donor transport for the E12.5 board, built on the v6 LS-WOT generator (harness_v14/t1v6.py).

build_T1(prev_counts, donor_counts, prev_labels, donor_labels, panel, lam, h, kappa, n_cells, seed, depth_quantile)
  * Fit(prev, donor): joint 60-state partition of the previous stage and the donor stage; per-state within-type change = donor - prev.
  * compose('lswot', h): unbalanced-OT composition continuation one horizon unit ahead (h = (t_target - t_donor)/(t_donor - t_prev)).
  * emit(lam, h): every emitted cell is a real donor cell moved by lam x its state's within-type change (count space, zero-preserving).
  * depth: kappa < 1 binomially thins counts; depth_quantile in (0, 1] restricts the donor pool, per celltype, to the deepest fraction
    (depth matching by donor SELECTION; measured on B1 to substitute fully for thinning in the shallow direction).
Validated on the structural replica B1 (ref E8.5, donors E9.5, target E10.5; local anchors, 5 seeds), 29 Oct 2026:
  E9.5 verbatim 58.7 | +transport (lam 1, kappa 1) 62.4 | +kappa 0.8 64.8 | +kappa 0.63 66.8 (= R1 file, bit-identical behaviour) | kappa 0.5 67.2
  depth selection: shallow-stratified donors (median UMI 6970 ~ E10.5's 6723) 65.3 ; deepest donors 43.6 (wrong direction is catastrophic)
  same-depth replica R0: unnecessary thinning costs -2.4 (kappa 0.8) / -7.0 (kappa 0.63).
Nothing here reads board scores. Inputs are exact UMI counts (data6.recover_counts) and the released celltype labels.
"""
from __future__ import annotations
import os, sys, json, numpy as np, scipy.sparse as sp, pandas as pd, anndata as ad
HERE = os.path.dirname(os.path.abspath(__file__)); AR = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, ".."))  # t1v6/data6/vemodel vendored in harness_v16
import workdir as W  # VEC_WORK_DIR write redirection; identity when unset
import data6, t1v6, vemodel

FAMILY = dict(vemodel.FAMILY)
FAMILY.update({'Early VIC': 'MESENCHYME', 'EndoMT Endocardium': 'ENDOTHELIAL', 'Endocardium-1': 'ENDOTHELIAL', 'Endocardium-2': 'ENDOTHELIAL',
               'Epicardium': 'EPICARDIAL', 'Gut Endoderm': 'ENDODERM', 'Macrophage': 'BLOOD', 'OFT-CM': 'CM_OFT_RV'})

def depth_pool(C, labels, quantile, min_per_type=5):
    """Indices of the deepest `quantile` fraction of cells within each celltype (quantile 1.0 = all cells)."""
    if quantile >= 1.0: return np.arange(C.shape[0])
    umi = np.asarray(C.sum(1)).ravel(); keep = []
    for ct in np.unique(labels):
        ii = np.where(labels == ct)[0]; k = max(min_per_type, int(round(len(ii) * quantile)))
        keep += list(ii[np.argsort(-umi[ii])[:k]])
    return np.sort(np.array(keep))

def build_T1(C_prev, C_donor, lab_prev, lab_donor, panel, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_quantile=1.0, transport=True, depth_neutral=False):
    """depth_neutral=True: if the previous stage is deeper than the donor stage (median UMI), binomially thin the previous stage to the donor's
    median depth BEFORE fitting the within-type change, so the continued change carries no depth component. Validated on the depth-structured
    replica (ref E8.5, donors E9.5 thinned to E10.5 depth, target E10.5): verbatim 64.2 | naive transport 63.3 | depth-neutral 66.8 (29 Oct 2026)."""
    lab_prev = np.asarray(lab_prev).astype(str); lab_donor = np.asarray(lab_donor).astype(str)
    depth_ratio = None
    if depth_neutral:
        mp, md = float(np.median(np.asarray(C_prev.sum(1)).ravel())), float(np.median(np.asarray(C_donor.sum(1)).ravel()))
        depth_ratio = md / mp
        if depth_ratio < 1.0: C_prev = t1v6.depth_transform(sp.csr_matrix(C_prev), depth_ratio, np.random.default_rng(seed + 2000))
    pool = depth_pool(C_donor, lab_donor, depth_quantile); Cd, ld = C_donor[pool], lab_donor[pool]
    if transport:
        fit = t1v6.Fit(C_prev, Cd, lab_prev, ld, np.array(panel), family_map=FAMILY, rate=t1v6.RATE_CHALLENGE, seed=0)
        share = fit.compose("lswot", h=h)
        Ce, me = fit.emit(share, lam=lam, h=h, n=n_cells, seed=seed); donors = pool[me["donor"]]
    else:
        rng = np.random.default_rng(seed); s = np.sort(rng.choice(Cd.shape[0], n_cells, replace=False)); Ce, donors = Cd[s], pool[s]
    if kappa < 1.0: Ce = t1v6.depth_transform(Ce, kappa, np.random.default_rng(seed + 1000))
    X = data6.to_log(Ce)
    o = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), var=pd.DataFrame(index=pd.Index(panel)))
    o.obs["celltype"] = pd.Categorical(lab_donor[donors]); o.obs["donor_index"] = donors
    o.obs.index = [f"pred_{i:05d}" for i in range(o.n_obs)]
    o.uns["t1_build"] = dict(lam=float(lam), h=float(h), kappa=float(kappa), n_cells=int(n_cells), seed=int(seed), depth_quantile=float(depth_quantile), transport=bool(transport), depth_neutral=bool(depth_neutral), depth_ratio=(float(depth_ratio) if depth_ratio is not None else None))
    return o

def load_counts(h5ad_path, cache_npz=None):
    A = ad.read_h5ad(h5ad_path, backed="r"); lab = A.obs["celltype"].astype(str).values
    if cache_npz and os.path.exists(W.cached(cache_npz)): C = sp.load_npz(W.cached(cache_npz)).tocsr()
    else:
        A = ad.read_h5ad(h5ad_path); C, err = data6.recover_counts(A.X)
        if cache_npz: sp.save_npz(W.mkparent(cache_npz), sp.csr_matrix(C))
    return C, lab

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--prev", required=True); ap.add_argument("--donor", required=True); ap.add_argument("--prev-npz"); ap.add_argument("--donor-npz")
    ap.add_argument("--panel", required=True); ap.add_argument("--out", required=True); ap.add_argument("--lam", type=float, default=1.0); ap.add_argument("--h", type=float, default=1.0)
    ap.add_argument("--kappa", type=float, default=1.0); ap.add_argument("--n-cells", type=int, default=5000); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--depth-quantile", type=float, default=1.0); ap.add_argument("--no-transport", action="store_true"); ap.add_argument("--depth-neutral", action="store_true")
    a = ap.parse_args(); panel = [l.strip() for l in open(a.panel) if l.strip()]
    Cp, lp = load_counts(a.prev, a.prev_npz); Cd, ld = load_counts(a.donor, a.donor_npz)
    o = build_T1(Cp, Cd, lp, ld, panel, a.lam, a.h, a.kappa, a.n_cells, a.seed, a.depth_quantile, not a.no_transport, a.depth_neutral); o.write_h5ad(W.mkparent(a.out)); print(W.out(a.out), o.shape)
