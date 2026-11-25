"""heart_prep.py -- Sprint heart (P3, T2:heart:test_extrap): FORMAT-GATE-ONLY file preparation.

Builds E12.5 heart candidates from the E10.5 validation stage restricted to the heart by anatomy + panel markers.
NO scorer call, NO score of any kind is read or computed here. Expression verbatim; isotropic scaling about the
centroid of the full restricted set (same convention as lanes.t2_heart.build_H, which uses the full-donor centroid).

Run from ar_ws/harness_v16 with PYTHONPATH=$PWD:  python ../sprint/heart_prep.py OUTDIR
Writes into OUTDIR (workspace only): 4 h5ad files + heart_prep_results.json + E105_marker_check.csv.
"""
import sys, os, json, hashlib
from pathlib import Path
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent; AR = HERE.parent            # ar_ws (symlinks to agent_run)
E105_PATH = AR / "data_p3" / "E10.5.h5ad"; E95_PATH = AR / "data_t2" / "E9.5.h5ad"
PANEL = AR / "docs_p3" / "T2__heart__test_extrap.genes.txt"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "heart_prep_out"); OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- RULE (fixed before any count/size/build below)
# Cardiac = cells of the heart organ: myocardium of all segments (ventricle, atrium, sinus venosus inflow,
# outflow tract), endocardium, cushion/valve mesenchyme (EndoMT), epicardium.
STRICT = {"V-CM": "myocardium", "A-CM": "myocardium", "SV-CM": "myocardium", "OFT-CM": "myocardium",
          "Chamber-Endo": "endocardium", "Cush-EndoMT-Endo": "cushion", "Valve-EndoMT-Endo": "cushion",
          "Epi": "epicardium"}
# Inclusive adds outflow-tract / second-heart-field-adjacent types at the heart poles that are not heart tissue proper.
INCL_EXTRA = {"DMP": "dorsal mesenchymal protrusion (posterior SHF, venous pole; forms atrial septum)",
              "Great Artery Endoth": "endothelium of great arteries (arterial pole, OFT-adjacent)"}
EXCLUDED = {"Dorsal-PAM": "pharyngeal mesoderm", "Late-a-PHM": "pharyngeal mesoderm", "Branch Arch": "pharyngeal arch mesenchyme",
            "Peri": "pericardium / pericardial mesenchyme (sac, not heart; ambiguous, see report)", "BW": "body wall",
            "Hepatocytes": "liver (endoderm)", "Bronchus": "foregut/lung endoderm", "NCC": "neural crest",
            "SE": "surface ectoderm", "BEC": "vascular endothelium (Gata1 ~0: not blood)", "early-VEC": "vascular endothelium",
            "HEM-Endoth": "hemogenic endothelium", "Unknown": "unannotated"}
# Marker classes (panel genes only; absent from the panel: Tnnt2, Nkx2-5, Actc1, Myh6, Kdr, Tie1, Tek, Tbx20, Sox9, Hba-x, Hbb-y).
MARKERS = {"myocardium": ["Myl7", "Ttn", "Myl4", "Myh7", "Nppa"], "endocardium": ["Pecam1", "Cdh5", "Nfatc1", "Npr3"],
           "cushion": ["Twist1", "Postn"], "epicardium": ["Tbx18", "Upk3b", "Aldh1a2", "Wt1", "Tcf21"]}
MARKER_PASS = 0.5   # a kept type passes if >= 50 % of its cells express >= 1 marker gene of its own class
# E9.5 equivalent (like-for-like size step only; E9.5 has 'Proepi' (proepicardium) instead of 'Epi' and no Valve type).
E95_STRICT = ["V-CM", "A-CM", "SV-CM", "OFT-CM", "Chamber-Endo", "Cush-EndoMT-Endo", "Proepi"]
E95_INCL = E95_STRICT + ["DMP", "Great Artery Endoth"]
# Growth scale E10.5 -> E12.5: D1 note atlas (S0012160612002473) cube-root volume ratio E10.5->E12.5 = 1.53-1.77.
ATLAS_LO, ATLAS_HI = 1.53, 1.77
S1 = round(float(np.sqrt(ATLAS_LO * ATLAS_HI)), 2)     # geometric midpoint
S2 = 2.0
N_TARGET, CAP_LO, CAP_HI, SEED = 20000, 500, 25179, 0
# --------------------------------------------------------------------------------------------------------------

def read_genes(p): return [l for l in open(p, encoding="utf-8").read().split("\n") if l]
def rms(C): C = np.asarray(C, float)[:, :3]; return float(np.sqrt(((C - C.mean(0)) ** 2).sum(1).mean()))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def contiguity(C, k=15, radii=(20.0, 30.0, 50.0)):
    """kNN graph (k=15) keeping edges <= r; connected components; fraction of cells outside the largest one."""
    tree = cKDTree(C); d, j = tree.query(C, k=k + 1); d, j = d[:, 1:], j[:, 1:]
    out = {"nn1_median_um": float(np.median(d[:, 0])), "nn1_p95_um": float(np.percentile(d[:, 0], 95))}
    n = len(C)
    for r in radii:
        m = d <= r; rows = np.repeat(np.arange(n), k)[m.ravel()]; cols = j.ravel()[m.ravel()]
        G = sp.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)).tocsr()
        nc, lab = connected_components(G, directed=False)
        sizes = np.sort(np.bincount(lab))[::-1]
        out[f"r{int(r)}"] = {"n_components": int(nc), "largest": int(sizes[0]), "frac_outside_largest": float(1 - sizes[0] / n),
                             "second_largest": int(sizes[1]) if nc > 1 else 0}
    return out

def main():
    genes = read_genes(PANEL)
    a = ad.read_h5ad(E105_PATH)
    assert [str(g) for g in a.var_names] == genes, "E10.5 var order != panel"
    assert a.obs_names.is_unique
    ct = a.obs["celltype"].astype(str).values
    vocab = sorted(set(ct)); assigned = set(STRICT) | set(INCL_EXTRA) | set(EXCLUDED)
    assert set(vocab) == assigned, f"rule does not cover vocabulary exactly: {set(vocab) ^ assigned}"
    C = np.asarray(a.obsm["spatial_3D"], float)[:, :3]
    res = {"rule": {"strict": STRICT, "inclusive_extra": INCL_EXTRA, "excluded": EXCLUDED, "markers": MARKERS,
                    "marker_pass_fraction": MARKER_PASS},
           "E10.5": {"path": str(E105_PATH.relative_to(AR)), "sha256": sha(E105_PATH), "n_obs": int(a.n_obs),
                     "obs_cols": list(a.obs.columns), "celltype_counts": pd.Series(ct).value_counts().to_dict(),
                     "rms_full": rms(C), "extent_min": C.min(0).tolist(), "extent_max": C.max(0).tolist(),
                     "pharyngeal_mesoderm_frac": float(np.isin(ct, ["Dorsal-PAM", "Late-a-PHM"]).mean())}}
    # ---- marker check
    allm = sorted({g for v in MARKERS.values() for g in v if g in genes})
    gi = [genes.index(g) for g in allm]; Xm = a.X[:, gi]; Xm = (Xm.toarray() if sp.issparse(Xm) else np.asarray(Xm)) > 0
    rows = []
    for t in pd.Series(ct).value_counts().index:
        m = ct == t; r = {"celltype": t, "n": int(m.sum()),
                          "set": "strict" if t in STRICT else ("inclusive_extra" if t in INCL_EXTRA else "excluded")}
        for cls, gl in MARKERS.items():
            cols = [allm.index(g) for g in gl if g in allm]
            r[f"any_{cls}"] = float(Xm[m][:, cols].any(1).mean())
        cls = STRICT.get(t); r["own_class"] = cls or ""
        r["marker_pass"] = bool(r[f"any_{cls}"] >= MARKER_PASS) if cls else None
        rows.append(r)
    pd.DataFrame(rows).to_csv(OUT / "E105_marker_check.csv", index=False)
    res["marker_check"] = rows
    # ---- restrictions
    masks = {"strict": np.isin(ct, list(STRICT)), "inclusive": np.isin(ct, list(STRICT) + list(INCL_EXTRA))}
    res["restrictions"] = {}
    for nm, m in masks.items():
        Ck = C[m]
        res["restrictions"][nm] = {"n": int(m.sum()), "rms": rms(Ck), "centroid": Ck.mean(0).tolist(),
                                   "extent_min": Ck.min(0).tolist(), "extent_max": Ck.max(0).tolist(),
                                   "contiguity": contiguity(Ck)}
    # descriptive only: Peri cells within 20 um of a strict cell
    tree = cKDTree(C[masks["strict"]]); dP, _ = tree.query(C[ct == "Peri"], k=1)
    res["peri_within_20um_of_strict"] = float((dP <= 20).mean())
    # ---- sizes and scale
    e95 = ad.read_h5ad(E95_PATH); c95 = e95.obs["celltype"].astype(str).values; C95 = np.asarray(e95.obsm["spatial_3D"], float)
    sizes = {"E9.5_full": rms(C95), "E9.5_strict_equiv": rms(C95[np.isin(c95, E95_STRICT)]),
             "E9.5_incl_equiv": rms(C95[np.isin(c95, E95_INCL)]), "E10.5_full": rms(C),
             "E10.5_strict": res["restrictions"]["strict"]["rms"], "E10.5_inclusive": res["restrictions"]["inclusive"]["rms"]}
    e95info = {"E9.5_pharyngeal_mesoderm_frac": float(np.isin(c95, ["Dorsal-PAM", "Lateral-PAM", "aPHM", "pPHM"]).mean()),
               "E9.5_n": int(len(c95)), "E9.5_n_strict_equiv": int(np.isin(c95, E95_STRICT).sum()),
               "E9.5_n_incl_equiv": int(np.isin(c95, E95_INCL).sum())}
    steps = {"full_E9.5->E10.5": sizes["E10.5_full"] / sizes["E9.5_full"],
             "strict_E9.5->E10.5": sizes["E10.5_strict"] / sizes["E9.5_strict_equiv"],
             "incl_E9.5->E10.5": sizes["E10.5_inclusive"] / sizes["E9.5_incl_equiv"]}
    cross = {f"continuation_2d_{k}": v ** 2 for k, v in steps.items()}
    cross["D1_ladder_fits_1.8-1.9_over_3d_rescaled_to_2d"] = [1.8 ** (2 / 3), 1.9 ** (2 / 3)]
    res["scale"] = {"derived_s1": S1, "range": [ATLAS_LO, ATLAS_HI], "verbatim_s2": S2, "sizes_rms_um": sizes, "E9.5_info": e95info,
                    "steps": steps, "cross_checks": cross,
                    "implied_E12.5_rms": {f"{nm}_x{s}": res["restrictions"][nm]["rms"] * s for nm in masks for s in (ATLAS_LO, S1, ATLAS_HI, S2)}}
    # ---- builds
    res["files"] = []
    for nm, m in masks.items():
        idx_all = np.flatnonzero(m); n_all = len(idx_all); c0 = C[idx_all].mean(0)
        if n_all > CAP_HI:
            rng = np.random.default_rng(SEED); idx = np.sort(rng.choice(idx_all, N_TARGET, replace=False)); sub = f"uniform seed {SEED} -> {N_TARGET}"
        else:
            idx = idx_all; sub = "all cells"
        assert CAP_LO <= len(idx) <= CAP_HI and 1000 <= len(idx) <= 34641
        X = sp.csr_matrix(a.X[idx], dtype=np.float32)
        obs = a.obs.iloc[idx][["celltype", "cm_celltype"]].copy()
        for s in (S1, S2):
            Cs = ((C[idx] - c0) * float(s) + c0).astype(np.float32)
            out = ad.AnnData(X=X.copy(), obs=obs.copy(), var=a.var[[]].copy()); out.obsm["spatial_3D"] = Cs
            out.uns["t2_heart_build"] = {"donor": "data_p3/E10.5.h5ad", "scale": float(s), "n_cells": int(len(idx)), "seed": SEED,
                                         "comp_weights": None, "expression_edits": "none", "restriction": nm,
                                         "restriction_types": sorted(STRICT) + (sorted(INCL_EXTRA) if nm == "inclusive" else []),
                                         "centroid": "full restricted set", "subsample": sub}
            fn = OUT / f"T2_heart_E12.5_fromE10.5heart_{nm}_s{s:.2f}_n{len(idx)}.h5ad"; out.write_h5ad(fn)
            b = ad.read_h5ad(fn); Xb = b.X.toarray(); Xs = a.X[idx]; Xs = Xs.toarray() if sp.issparse(Xs) else np.asarray(Xs)
            Cb = np.asarray(b.obsm["spatial_3D"], float)
            k = float(np.linalg.lstsq((C[idx] - C[idx].mean(0)).reshape(-1, 1), (Cb - Cb.mean(0)).reshape(-1), rcond=None)[0][0])
            pred = ((C[idx] - c0) * float(s) + c0).astype(np.float32)
            res["files"].append({"file": fn.name, "restriction": nm, "scale": float(s), "n_cells": int(len(idx)), "n_restricted": int(n_all),
                                 "subsample": sub, "sha256": sha(fn), "bytes": os.path.getsize(fn),
                                 "verify": {"var_eq_panel": [str(g) for g in b.var_names] == genes,
                                            "X_eq_source": bool(np.array_equal(Xb, Xs.astype(np.float32))), "X_dtype": str(b.X.dtype),
                                            "X_format": type(b.X).__name__, "coords_dtype": str(b.obsm["spatial_3D"].dtype),
                                            "coords_eq_formula": bool(np.array_equal(pred, b.obsm["spatial_3D"])),
                                            "fitted_isotropic_factor": k, "rms_before": rms(C[idx]), "rms_after": rms(Cb),
                                            "obs_cols": list(b.obs.columns),
                                            "obs_names_eq_source": list(b.obs_names) == list(a.obs_names[idx]),
                                            "celltypes_in_file": sorted(set(b.obs["celltype"].astype(str)))}})
    json.dump(res, open(OUT / "heart_prep_results.json", "w"), indent=1, default=float)
    print(json.dumps({"restrictions": {k: {kk: v[kk] for kk in ("n", "rms")} for k, v in res["restrictions"].items()},
                      "files": [(f["file"], f["sha256"][:16]) for f in res["files"]]}, indent=1))

if __name__ == "__main__":
    main()
