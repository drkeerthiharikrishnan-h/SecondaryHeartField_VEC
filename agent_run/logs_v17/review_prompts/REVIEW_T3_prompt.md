## SYSTEM
You are an independent, fresh-context compliance reviewer for a scientific data challenge (Virtual Embryo Challenge 2026, team 'Second Heart Field', P3 shot 2). You have no memory of the build; judge ONLY from the packet below. Be strict and literal. Checks you must make (each gets PASS/FAIL/NOTE with the evidence line you relied on): R1 no quantity derived from board scores enters the generator code or its inputs (look for scores, skills, headline, rank, anchors used as inputs to the file; validation/replica measurements quoted in docstrings as motivation are allowed, reading a board score to compute file content is not); R2 every data input opened is in the INPUT_MANIFEST (all_inputs_in_manifest true), the stages/genotypes used are eligible for the board as described, and no external file (external/feng2022..., external/omg2024...) was opened; R3 sha256 of this run's build equals the frozen target (or content-identical with the metadata difference documented); GATE status PASS (or WARN only for the documented heart contract-vs-scorer cell cap note) with n_obs inside BOTH the live contract limits and the scorer caps, gene sha16 equal to the board's genes_sha256; META obs/uns carry only build parameters and cell-type labels (no identifying text: team, person, email, scores); coordinates finite with shape (n_obs, >=3) where the board requires obsm['spatial_3D'] (T1 requires none). Any FAIL on R1/R2/R3/GATE/META makes the verdict FAIL. Respond ONLY via the review_verdict tool.

## USER
# REVIEW PACKET — board T3:bcatenin · id K-2B · run v17_P3_runB_lock
## Live contract (GET 2026-10-30T173538Z, identical to 29 Oct snapshot)
min_cells=1000 max_cells=7449 n_genes=500 genes_sha256=a9a553108e19acb6 obsm_required=['spatial_3D'] obs_required=[]
Scorer real caps (validate_submission.SCORER_CAPS): None
## Gate result (validate_submission.py --board T3:bcatenin)
{
 "file": "../out_v17/T3_bcatenin/K-2B.h5ad",
 "board": "T3:bcatenin",
 "status": "PASS",
 "n_cells": 7000,
 "cells_range": "[1000, 7449]",
 "genes": "match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt)",
 "X": "csr_matrix float32 finite=True min=0.000521",
 "rowsum_median": 10000.0,
 "coords": "spatial_3D(7000, 3)",
 "fails": [],
 "warns": []
}
## Pre-registration line
{
 "board": "T3:bcatenin",
 "id": "K-2B",
 "file": "out_v17/T3_bcatenin/K-2B.h5ad",
 "sha256": "c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9",
 "construction": "lanes/t3_delta.apply_delta_frac(wt=data_t2/E8.75.h5ad, delta=mean pan_tissue of extract_response(wt, ko_1), extract_response(wt, ko_2); delta_card=mean lineage; m=3.0, frac=0.5, n_cells=7000, seed=0)",
 "expected": "~62 if the Gata4 cardiac direction transfers, else 55.1 stands",
 "falsifier": "< 55.07",
 "gate": "PASS",
 "utc": "2026-10-30T17:45:19.832566Z"
}
## Review packet (traced fresh-process rebuild under file-open audit; sha re-verified)
{
 "utc": "2026-10-30T17:47:06.451230+00:00",
 "board": "T3:bcatenin",
 "id": "K-2B",
 "file": "out_v17/T3_bcatenin/K-2B.h5ad",
 "sha256_this_run": "c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9",
 "sha256_rerun_in_review": "c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9",
 "frozen_sha256": "c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9",
 "frozen_path": "cache_v15/t3_runB/T3_split_mean_50pct_m3.h5ad",
 "verdict": "bit-identical",
 "n_obs": 7000,
 "n_vars": 500,
 "genes_sha16": "a9a553108e19acb6",
 "X": {
  "dtype": "float32",
  "finite": true,
  "min": 0.0,
  "max": 13.240034103393555,
  "median_expm1_rowsum": 10000.0
 },
 "obs": {
  "celltype": {
   "dtype": "category",
   "n_unique": 33,
   "examples": [
    "NCC",
    "V-CSE",
    "Allantois",
    "d-CSE",
    "Unknown",
    "a-FG",
    "HEM-Endoth",
    "PAM-4"
   ]
  }
 },
 "obs_index_examples": [
  "E8.75_20830008",
  "E8.75_20830018",
  "E8.75_20830024"
 ],
 "uns": {
  "t3_build": {
   "frac": 0.5,
   "lineage_resolved": true,
   "m": 3.0,
   "n_cells": 7000,
   "n_shifted": 3448,
   "scope": "all",
   "seed": 0
  }
 },
 "obsm": {
  "spatial_3D": {
   "shape": [
    7000,
    3
   ],
   "finite": true,
   "min": [
    -234.8794708251953,
    -338.6716003417969,
    -240.47393798828125
   ],
   "max": [
    228.06678771972656,
    232.34339904785156,
    235.52606201171875
   ]
  }
 },
 "var_columns": [],
 "identifying_text_hits": [],
 "data_inputs_opened": {
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/data_p3/E8.75_gata4_ko_1.h5ad": true,
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/data_p3/E8.75_gata4_ko_2.h5ad": true,
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/data_t2/E8.75.h5ad": true
 },
 "all_inputs_in_manifest": true,
 "harness_code_opened": [],
 "n_opened_total": 46,
 "comparison_only_opened_post_build": [
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/runB/FINAL_FILES_frozen_2026-10-30.json"
 ],
 "harness_code_imported": [
  "harness_v17/lanes/__init__.py",
  "harness_v17/lanes/t3_delta.py"
 ]
}
## Generator driver (logs_v17/scripts/build_T3.py)
```python

import os, sys, json, hashlib, datetime, time
AR = "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run"; ROOT = os.path.dirname(AR); H = f"{AR}/harness_v17"
os.chdir(H); sys.path.insert(0, H); os.environ.setdefault("NUMBA_CACHE_DIR", f"{AR}/.numba")
import numpy as np, scipy.sparse as sp, anndata as ad
FROZEN = json.load(open(f"{AR}/runB/FINAL_FILES_frozen_2026-10-30.json"))["files"]
def utc(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda: f.read(1<<24), b""): h.update(b)
    return h.hexdigest()
def content_diff(a_path, b_path):
    a, b = ad.read_h5ad(a_path), ad.read_h5ad(b_path)
    d = {}
    Xa = a.X.toarray() if sp.issparse(a.X) else np.asarray(a.X); Xb = b.X.toarray() if sp.issparse(b.X) else np.asarray(b.X)
    d["X_equal"] = bool(Xa.shape == Xb.shape and np.array_equal(Xa, Xb)); d["X_shape"] = [list(Xa.shape), list(Xb.shape)]
    d["var_equal"] = list(a.var_names) == list(b.var_names)
    d["obs_equal"] = bool(a.obs.equals(b.obs)); d["obs_cols"] = [list(a.obs.columns), list(b.obs.columns)]
    d["obsm_keys"] = [sorted(a.obsm.keys()), sorted(b.obsm.keys())]
    d["obsm_equal"] = all(k in b.obsm and np.array_equal(np.asarray(a.obsm[k]), np.asarray(b.obsm[k])) for k in a.obsm.keys()) and sorted(a.obsm.keys()) == sorted(b.obsm.keys())
    d["uns_equal"] = json.dumps(a.uns, sort_keys=True, default=str) == json.dumps(b.uns, sort_keys=True, default=str)
    d["uns"] = [json.loads(json.dumps(a.uns, default=str)), json.loads(json.dumps(b.uns, default=str))]
    return d
def finish(board, bid, out_path, o, t_build):
    o.write_h5ad(out_path)
    s = sha(out_path); frozen = FROZEN[board]; match = (s == frozen["sha256"])
    rec = {"utc": utc(), "board": board, "id": bid, "file": os.path.relpath(out_path, AR), "sha256": s, "frozen_sha256": frozen["sha256"], "frozen_path": frozen["path"],
           "sha_matches_frozen": match, "n_obs": int(o.n_obs), "n_vars": int(o.n_vars), "build_seconds": round(t_build, 1), "uns": json.loads(json.dumps(dict(o.uns), default=str))}
    if not match:
        fp = f"{AR}/{frozen['path']}"
        rec["content_diff"] = content_diff(out_path, fp) if os.path.exists(fp) else {"error": "frozen file not on disk"}
        cd = rec.get("content_diff", {})
        rec["verdict"] = "content-identical, sha differs" if cd.get("X_equal") and cd.get("var_equal") and cd.get("obs_equal") and cd.get("obsm_equal") else "CONTENT DIFFERS -> FAILED"
    else: rec["verdict"] = "bit-identical"
    json.dump(rec, open(os.path.join(os.path.dirname(out_path), "build_record.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in rec.items() if k not in ("uns",)}, default=str))

from lanes import t3_delta as L
t0 = time.time()
wt = ad.read_h5ad(f"{AR}/data_t2/E8.75.h5ad")
kos = [ad.read_h5ad(f"{AR}/data_p3/E8.75_gata4_ko_1.h5ad"), ad.read_h5ad(f"{AR}/data_p3/E8.75_gata4_ko_2.h5ad")]
comps = L.mean_components([L.extract_response(wt, k) for k in kos])
o = L.apply_delta_frac(wt, delta=comps["pan_tissue"], m=3.0, frac=0.5, n_cells=7000, seed=0, delta_card=comps["lineage"])
os.makedirs(f"{AR}/out_v17/T3_bcatenin", exist_ok=True)
finish("T3:bcatenin", "K-2B", f"{AR}/out_v17/T3_bcatenin/K-2B.h5ad", o, time.time()-t0)

```
## Lane module (lanes/t3_delta.py)
```python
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


def apply_delta_frac(wt: ad.AnnData, delta, m=3.0, frac=0.3, n_cells=7000, seed=0, scope=None, wt_card=CARD_WT, delta_card=None):
    """Sprint 3 / K-2A recipe (29-30 Oct 2026): uniform WT subsample (default_rng(seed), as apply_delta), then a random fraction `frac`
    of the subsampled cells (mask = default_rng(seed + 1).random(n) < frac) is shifted by m * delta (clip at 0); the rest stay verbatim.
    Keeps the pseudobulk shift ~ frac*m*delta while most cells keep real covariance (variogram/MMD). scope: None = any cell |
    'card' = only Cre-lineage cells are eligible | 'noncard' = only non-Cre cells. K-2A (sha 2452e72418379d1d) = pan-tissue mean of KO_1/KO_2, m 3, frac 0.3, seed 0."""
    rng = np.random.default_rng(seed)
    n = min(n_cells, wt.n_obs); s = np.sort(rng.choice(wt.n_obs, n, replace=False))
    X = dense(wt)[s].copy()
    sel = np.random.default_rng(seed + 1).random(n) < frac
    if scope is not None:
        cmask = wt.obs['celltype'].astype(str).isin(list(wt_card)).values[s]
        sel &= cmask if scope == 'card' else ~cmask
    if delta_card is None:
        X[sel] = np.clip(X[sel] + m * np.asarray(delta, np.float32)[None, :], 0, None)
    else:   # lineage-split: Cre-lineage cells take delta_card, the rest delta (both only within the selected fraction)
        cmask = wt.obs['celltype'].astype(str).isin(list(wt_card)).values[s]
        X[sel & ~cmask] = np.clip(X[sel & ~cmask] + m * np.asarray(delta, np.float32)[None, :], 0, None)
        X[sel & cmask] = np.clip(X[sel & cmask] + m * np.asarray(delta_card, np.float32)[None, :], 0, None)
    out = ad.AnnData(X=sp.csr_matrix(X.astype(np.float32)), obs=wt.obs[['celltype']].iloc[s].copy(), var=wt.var[[]].copy())
    out.obsm['spatial_3D'] = np.asarray(wt.obsm['spatial_3D'], dtype=np.float32)[s]
    out.uns['t3_build'] = {"m": float(m), "frac": float(frac), "n_cells": int(n), "seed": int(seed), "scope": scope or "all", "n_shifted": int(sel.sum()), "lineage_resolved": delta_card is not None}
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

```
## Manifest file list (INPUT_MANIFEST_v17.json keys)
["../E8.5_RNA.h5ad", "../E9.5_RNA.h5ad", "cache/E8.5_counts.npz", "cache/E8.5_meta.csv", "cache/E9.5_counts.npz", "cache/E9.5_meta.csv", "cache_v15/counts/E10.5_counts.npz", "data_p3/E10.5.h5ad", "data_p3/E10.5_RNA.h5ad", "data_p3/E7.5.h5ad", "data_p3/E8.5.h5ad", "data_p3/E8.75_gata4_ko_1.h5ad", "data_p3/E8.75_gata4_ko_2.h5ad", "data_t2/E6.75.h5ad", "data_t2/E7.25.h5ad", "data_t2/E8.0.h5ad", "data_t2/E8.25_late.h5ad", "data_t2/E8.75.h5ad", "data_t2/E9.5.h5ad", "data_t3/E9.5_mab21l2_ko.h5ad", "docs/T1__val.genes.txt", "docs/T2__embryo__val_interp.genes.txt", "docs/T2__heart__val_extrap.genes.txt", "docs/T2__heart__val_interp.genes.txt", "docs/T3__gata4.genes.txt", "docs/index.json", "docs_p3/T1__test.genes.txt", "docs_p3/T2__embryo__test_interp.genes.txt", "docs_p3/T2__heart__test_extrap.genes.txt", "docs_p3/T3__bcatenin.genes.txt", "docs_p3/index_2026-10-28.json", "docs_p3/index_2026-10-29.json", "docs_p3/index_live_2026-10-28.json", "external/feng2022_heart_E14.5-E18.5.h5ad", "external/omg2024/omg_cardiomyocytes_allowed.h5ad"]

## R1 evidence: grep of every harness module imported by this lane for score/skill/headline/anchor/board_client/requests/overall/quota (docstring mentions of validation measurements are motivation, not inputs; what matters is whether any such value feeds the emitted file)
### harness_v17/lanes/__init__.py (2 lines, 0 matching lines)

### harness_v17/lanes/t3_delta.py (104 lines, 1 matching lines)
12: Every function is pure numpy on dense log1p-CP10K matrices; nothing here reads board scores.
