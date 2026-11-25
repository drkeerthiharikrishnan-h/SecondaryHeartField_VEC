"""T3 lane (harness_v15): knockout response templates applied to real wild-type cells.

Inputs : WT reference h5ad (E8.75, 500-gene panel, obsm['spatial_3D']), KO h5ads (Gata4 KO_1/KO_2 at E8.75; Mab21l2 at E9.5 with WT E9.5).
Outputs: prediction h5ad = a uniform subsample of WT cells (coordinates verbatim) whose log-expression is shifted by a
         per-gene delta (optionally lineage-resolved): X' = clip(X + m * delta, 0).

Components (measured 28-29 Oct 2026 on the exact T3:gata4 replica, see prelock_v15/t3_REPORT.md):
  * pan-tissue component  = pseudobulk(KO cells in Cre-INACTIVE tissues) - pseudobulk(WT cells in the same tissues).
    Gata4-independent by construction; replicates across the two Gata4 embryos (rho 0.91); worth +14..16 over wt_identity on K1.
  * lineage component     = same difference inside the Cre (cardiac / pharyngeal mesoderm) lineages; contains the KO-specific biology.
  * generic across KOs    = NOT supported: Gata4 vs Mab21l2 pseudobulk deltas have rho -0.14 (different stage, slide and WT).
Every function is pure numpy on dense log1p-CP10K matrices; nothing here reads board scores.
"""
from __future__ import annotations
import numpy as np, scipy.sparse as sp, anndata as ad

CARD_WT = {'V-CM','IFT-CM','Endo','Intra-Endoth-1','Intra-Endoth-2','aPHM','pPHM','Peri','PAM-1','PAM-2','PAM-3','PAM-4','LPM','JCF'}
NONCARD_WT = {'Neural Tube','NCC','D-FG','Lateral FG','a-FG','Gut Endoderm','Hindgut','pSE','SOM','Forebrain','Caudal Epiblast'}
CARD_KO = {'CM','Endocardium/Intra-Embryonic Endothelium','Anterior Pharyngeal Mesoderm','Posterior Pharyngeal Mesoderm','Pericardium/Body Wall'}
NONCARD_KO = {'Neural Tube','NCC-1','NCC-2','NCC-3','Dorsal Foregut','Ventral Foregut','Dorsal Surface Ectoderm','Ventral Surface Ectoderm','Paraxial Mesoderm-1','Paraxial Mesoderm-2'}

def dense(a):
    X = a.X.toarray() if sp.issparse(a.X) else np.asarray(a.X)
    return X.astype(np.float32)

def extract_response(wt: ad.AnnData, ko: ad.AnnData, wt_card=CARD_WT, wt_non=NONCARD_WT, ko_card=CARD_KO, ko_non=NONCARD_KO):
    """Return dict(global, pan_tissue, lineage) per-gene deltas (KO - WT pseudobulk of log1p CP10K)."""
    assert list(wt.var_names) == list(ko.var_names)
    Xw, Xk = dense(wt), dense(ko)
    lw, lk = wt.obs['celltype'].astype(str).values, ko.obs['celltype'].astype(str).values
    g = Xk.mean(0) - Xw.mean(0)
    pan = Xk[np.isin(lk, list(ko_non))].mean(0) - Xw[np.isin(lw, list(wt_non))].mean(0)
    lin = Xk[np.isin(lk, list(ko_card))].mean(0) - Xw[np.isin(lw, list(wt_card))].mean(0)
    return {"global": g, "pan_tissue": pan, "lineage": lin}

def mean_components(responses):
    keys = responses[0].keys()
    return {k: np.mean([r[k] for r in responses], axis=0) for k in keys}

def apply_delta(wt: ad.AnnData, delta_all, delta_card=None, m=1.0, sparse_thr=0.0, n_cells=7000, seed=0, wt_card=CARD_WT):
    """Uniform subsample of WT cells (coordinates verbatim); shift log-expression by m*delta (clip at 0).
    delta_card, if given, replaces delta_all inside the Cre lineages (wt_card labels)."""
    rng = np.random.default_rng(seed)
    n = min(n_cells, wt.n_obs); s = np.sort(rng.choice(wt.n_obs, n, replace=False))
    X = dense(wt)[s].copy()
    da = np.where(np.abs(delta_all) >= sparse_thr, delta_all, 0.0).astype(np.float32)
    if delta_card is None:
        X = np.clip(X + m * da[None, :], 0, None)
    else:
        cmask = wt.obs['celltype'].astype(str).isin(list(wt_card)).values[s]
        dc = np.where(np.abs(delta_card) >= sparse_thr, delta_card, 0.0).astype(np.float32)
        X[~cmask] = np.clip(X[~cmask] + m * da[None, :], 0, None)
        X[cmask] = np.clip(X[cmask] + m * dc[None, :], 0, None)
    out = ad.AnnData(X=sp.csr_matrix(X.astype(np.float32)), obs=wt.obs[['celltype']].iloc[s].copy(), var=wt.var[[]].copy())
    out.obsm['spatial_3D'] = np.asarray(wt.obsm['spatial_3D'], dtype=np.float32)[s]
    out.uns['t3_build'] = {"m": float(m), "sparse_thr": float(sparse_thr), "n_cells": int(n), "seed": int(seed), "lineage_resolved": delta_card is not None}
    return out

def build_candidates(wt_path, ko_paths, out_dir, n_cells=7000, seed=0):
    """Build the pre-registered beta-catenin candidate set from the WT E8.75 file and the two Gata4 KO files."""
    import os, json
    wt = ad.read_h5ad(wt_path); kos = [ad.read_h5ad(p) for p in ko_paths]
    comps = mean_components([extract_response(wt, k) for k in kos])
    os.makedirs(out_dir, exist_ok=True); files = {}
    specs = {
        "T3_K0_wt_identity":         dict(delta_all=np.zeros(wt.n_vars), m=0.0),
        "T3_pan_m1":                 dict(delta_all=comps["pan_tissue"], m=1.0),
        "T3_pan_m1_card05":          dict(delta_all=comps["pan_tissue"], delta_card=comps["pan_tissue"] + 0.5 * (comps["lineage"] - comps["pan_tissue"]), m=1.0),
        "T3_split_m15_gata4like":    dict(delta_all=comps["pan_tissue"], delta_card=comps["lineage"], m=1.5),
    }
    for name, kw in specs.items():
        a = apply_delta(wt, n_cells=n_cells, seed=seed, **kw); p = os.path.join(out_dir, name + ".h5ad"); a.write_h5ad(p); files[name] = p
    np.savez(os.path.join(out_dir, "gata4_components.npz"), genes=np.array(wt.var_names), **comps)
    return files

if __name__ == "__main__":
    import argparse, sys
    ap = argparse.ArgumentParser(); ap.add_argument("--wt", required=True); ap.add_argument("--ko", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--n-cells", type=int, default=7000); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(); print(build_candidates(a.wt, a.ko, a.out, a.n_cells, a.seed))
