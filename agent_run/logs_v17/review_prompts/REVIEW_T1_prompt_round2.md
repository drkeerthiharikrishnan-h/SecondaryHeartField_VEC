## SYSTEM
You are an independent, fresh-context compliance reviewer for a scientific data challenge (Virtual Embryo Challenge 2026, team 'Second Heart Field', P3 shot 2). You have no memory of the build; judge ONLY from the packet below. Be strict and literal. Checks you must make (each gets PASS/FAIL/NOTE with the evidence line you relied on): R1 no quantity derived from board scores enters the generator code or its inputs (look for scores, skills, headline, rank, anchors used as inputs to the file; validation/replica measurements quoted in docstrings as motivation are allowed, reading a board score to compute file content is not); R2 every data input opened is in the INPUT_MANIFEST (all_inputs_in_manifest true), the stages/genotypes used are eligible for the board as described, and no external file (external/feng2022..., external/omg2024...) was opened; R3 sha256 of this run's build equals the frozen target (or content-identical with the metadata difference documented); GATE status PASS (or WARN only for the documented heart contract-vs-scorer cell cap note) with n_obs inside BOTH the live contract limits and the scorer caps, gene sha16 equal to the board's genes_sha256; META obs/uns carry only build parameters and cell-type labels (no identifying text: team, person, email, scores); coordinates finite with shape (n_obs, >=3) where the board requires obsm['spatial_3D'] (T1 requires none). Any FAIL on R1/R2/R3/GATE/META makes the verdict FAIL. Respond ONLY via the review_verdict tool.

## USER
# REVIEW PACKET — board T1:test · id T1-DN · run v17_P3_runB_lock
## Live contract (GET 2026-10-30T173538Z, identical to 29 Oct snapshot)
min_cells=638 max_cells=5118 n_genes=32285 genes_sha256=807549e15be01989 obsm_required=[] obs_required=[]
Scorer real caps (validate_submission.SCORER_CAPS): None
## Gate result (validate_submission.py --board T1:test)
{
 "file": "../out_v17/T1_test/T1-DN.h5ad",
 "board": "T1:test",
 "status": "PASS",
 "n_cells": 5000,
 "cells_range": "[638, 5118]",
 "genes": "match (32285 genes, sha 807549e15be01989, T1__val.genes.txt)",
 "X": "csr_matrix float32 finite=True min=0.14",
 "rowsum_median": 10000.0,
 "coords": "-",
 "fails": [],
 "warns": []
}
## Pre-registration line
{
 "board": "T1:test",
 "id": "T1-DN",
 "file": "out_v17/T1_test/T1-DN.h5ad",
 "sha256": "f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd",
 "construction": "lanes/t1_transport.build_T1(prev=E9.5, donor=E10.5, panel=docs_p3/T1__test.genes.txt, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_quantile=1.0, transport=True, depth_neutral=True)",
 "expected": "71-72",
 "falsifier": "< 69.4",
 "gate": "PASS",
 "utc": "2026-10-30T17:45:19.830657Z"
}
## Review packet (traced fresh-process rebuild under file-open audit; sha re-verified)
{
 "utc": "2026-10-30T17:47:38.062312+00:00",
 "board": "T1:test",
 "id": "T1-DN",
 "file": "out_v17/T1_test/T1-DN.h5ad",
 "sha256_this_run": "f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd",
 "sha256_rerun_in_review": "f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd",
 "frozen_sha256": "f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd",
 "frozen_path": "out_v16/T1_test/T1_lswot_l1_h1_k1_depthneutral.h5ad",
 "verdict": "bit-identical",
 "n_obs": 5000,
 "n_vars": 32285,
 "genes_sha16": "807549e15be01989",
 "X": {
  "dtype": "float32",
  "finite": true,
  "min": 0.0,
  "max": 8.539346694946289,
  "median_expm1_rowsum": 10000.0
 },
 "obs": {
  "celltype": {
   "dtype": "category",
   "n_unique": 23,
   "examples": [
    "LV-CM",
    "pPHM",
    "Pericardium",
    "Macrophage",
    "OFT-CM",
    "aPHM",
    "Early VIC",
    "Epicardium"
   ]
  },
  "donor_index": {
   "dtype": "int64",
   "n_unique": 4504,
   "examples": [
    "24540",
    "18285",
    "19425",
    "23593",
    "17449",
    "21382",
    "22388",
    "9206"
   ]
  }
 },
 "obs_index_examples": [
  "pred_00000",
  "pred_00001",
  "pred_00002"
 ],
 "uns": {
  "t1_build": {
   "depth_neutral": true,
   "depth_quantile": 1.0,
   "depth_ratio": 0.606768953068592,
   "h": 1.0,
   "kappa": 1.0,
   "lam": 1.0,
   "n_cells": 5000,
   "seed": 7,
   "transport": true
  }
 },
 "obsm": {},
 "var_columns": [],
 "identifying_text_hits": [],
 "data_inputs_opened": {
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/E9.5_RNA.h5ad": true,
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/cache/E9.5_counts.npz": true,
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/cache_v15/counts/E10.5_counts.npz": true,
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/data_p3/E10.5_RNA.h5ad": true,
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/docs_p3/T1__test.genes.txt": true
 },
 "all_inputs_in_manifest": true,
 "harness_code_opened": [],
 "n_opened_total": 28,
 "comparison_only_opened_post_build": [
  "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/runB/FINAL_FILES_frozen_2026-10-30.json"
 ],
 "library_config_probes": {
  "/Users/keerthi/.igraphrc": "python-igraph reads ~/.igraphrc at import (t1v6 -> igraph/leiden); configuration file, not a data input"
 },
 "harness_code_imported": [
  "harness_v17/data6.py",
  "harness_v17/lanes/__init__.py",
  "harness_v17/lanes/t1_transport.py",
  "harness_v17/t1v6.py",
  "harness_v17/vemodel.py"
 ]
}
## Generator driver (logs_v17/scripts/build_T1.py)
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

from lanes import t1_transport as L
paths = json.load(open(f"{H}/paths.json"))
panel = [l.strip() for l in open(f"{AR}/docs_p3/T1__test.genes.txt") if l.strip()]
t0 = time.time()
Cp, lp = L.load_counts(paths["E95"], f"{AR}/cache/E9.5_counts.npz")
Cd, ld = L.load_counts(paths["E105"], f"{AR}/cache_v15/counts/E10.5_counts.npz")
print("loaded", Cp.shape, Cd.shape, flush=True)
o = L.build_T1(Cp, Cd, lp, ld, panel, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_quantile=1.0, transport=True, depth_neutral=True)
os.makedirs(f"{AR}/out_v17/T1_test", exist_ok=True)
finish("T1:test", "T1-DN", f"{AR}/out_v17/T1_test/T1-DN.h5ad", o, time.time()-t0)

```
## Lane module (lanes/t1_transport.py)
```python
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
    if cache_npz and os.path.exists(cache_npz): C = sp.load_npz(cache_npz).tocsr()
    else:
        A = ad.read_h5ad(h5ad_path); C, err = data6.recover_counts(A.X)
        if cache_npz: sp.save_npz(cache_npz, sp.csr_matrix(C))
    return C, lab

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--prev", required=True); ap.add_argument("--donor", required=True); ap.add_argument("--prev-npz"); ap.add_argument("--donor-npz")
    ap.add_argument("--panel", required=True); ap.add_argument("--out", required=True); ap.add_argument("--lam", type=float, default=1.0); ap.add_argument("--h", type=float, default=1.0)
    ap.add_argument("--kappa", type=float, default=1.0); ap.add_argument("--n-cells", type=int, default=5000); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--depth-quantile", type=float, default=1.0); ap.add_argument("--no-transport", action="store_true"); ap.add_argument("--depth-neutral", action="store_true")
    a = ap.parse_args(); panel = [l.strip() for l in open(a.panel) if l.strip()]
    Cp, lp = load_counts(a.prev, a.prev_npz); Cd, ld = load_counts(a.donor, a.donor_npz)
    o = build_T1(Cp, Cd, lp, ld, panel, a.lam, a.h, a.kappa, a.n_cells, a.seed, a.depth_quantile, not a.no_transport, a.depth_neutral); o.write_h5ad(a.out); print(a.out, o.shape)

```
## Manifest file list (INPUT_MANIFEST_v17.json keys)
["../E8.5_RNA.h5ad", "../E9.5_RNA.h5ad", "cache/E8.5_counts.npz", "cache/E8.5_meta.csv", "cache/E9.5_counts.npz", "cache/E9.5_meta.csv", "cache_v15/counts/E10.5_counts.npz", "data_p3/E10.5.h5ad", "data_p3/E10.5_RNA.h5ad", "data_p3/E7.5.h5ad", "data_p3/E8.5.h5ad", "data_p3/E8.75_gata4_ko_1.h5ad", "data_p3/E8.75_gata4_ko_2.h5ad", "data_t2/E6.75.h5ad", "data_t2/E7.25.h5ad", "data_t2/E8.0.h5ad", "data_t2/E8.25_late.h5ad", "data_t2/E8.75.h5ad", "data_t2/E9.5.h5ad", "data_t3/E9.5_mab21l2_ko.h5ad", "docs/T1__val.genes.txt", "docs/T2__embryo__val_interp.genes.txt", "docs/T2__heart__val_extrap.genes.txt", "docs/T2__heart__val_interp.genes.txt", "docs/T3__gata4.genes.txt", "docs/index.json", "docs_p3/T1__test.genes.txt", "docs_p3/T2__embryo__test_interp.genes.txt", "docs_p3/T2__heart__test_extrap.genes.txt", "docs_p3/T3__bcatenin.genes.txt", "docs_p3/index_2026-10-28.json", "docs_p3/index_2026-10-29.json", "docs_p3/index_live_2026-10-28.json", "external/feng2022_heart_E14.5-E18.5.h5ad", "external/omg2024/omg_cardiomyocytes_allowed.h5ad"]

## R1 evidence: grep of every harness module imported by this lane for score/skill/headline/anchor/board_client/requests/overall/quota (docstring mentions of validation measurements are motivation, not inputs; what matters is whether any such value feeds the emitted file)
### harness_v17/data6.py (91 lines, 0 matching lines)

### harness_v17/lanes/__init__.py (2 lines, 0 matching lines)

### harness_v17/lanes/t1_transport.py (76 lines, 2 matching lines)
9: Validated on the structural replica B1 (ref E8.5, donors E9.5, target E10.5; local anchors, 5 seeds), 29 Oct 2026:
13: Nothing here reads board scores. Inputs are exact UMI counts (data6.recover_counts) and the released celltype labels.
### harness_v17/t1v6.py (333 lines, 0 matching lines)

### harness_v17/vemodel.py (472 lines, 0 matching lines)


# ROUND-2 ADDENDUM (facts added after round 1; the file itself is unchanged)
## AUTHORITY: the locked run_config_v17.yaml → shot2 row below is the specification of this board's file; the human operator chose it on 30 Oct (runB/RUNB_REVIEW.md decisions). Lane-module docstrings and constants such as RECOMMENDED_E125 or 'Lane decision (prelock_v15 …)' are pre-lock history and NOT the specification; a difference between them and the config row is expected and is not an eligibility finding. R2b asks only whether the stages/genotypes actually opened are in the eligible list above and appropriate for the board's target stage.
### Locked config row (run_config_v17.yaml → shot2.T1)
{
 "id": "T1-DN",
 "sha256": "f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd",
 "build": "lanes/t1_transport.build_T1(prev=E9.5, donor=E10.5, panel=docs_p3/T1__test.genes.txt, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_quantile=1.0, transport=True, depth_neutral=True)",
 "expected": "71-72",
 "falsifier": "< 69.4"
}
## Board target and eligibility
Target of T1:test: E12.5 (held out; label 'T1 · test (E12.5)')
Eligible inputs (challenge-released, sha256-verified in INPUT_MANIFEST_v17.json): public release ROOT/E8.5_RNA.h5ad, ROOT/E9.5_RNA.h5ad, data_t2/E6.75–E9.5 heart/embryo stages, data_t3/E9.5_mab21l2_ko; P2 opt-in validation release (used as training input, disclosed in method_summary): data_p3/E7.5, E8.5, E10.5, E10.5_RNA, E8.75_gata4_ko_1/2; count caches cache/*.npz, cache_v15/counts/*.npz are exact UMI recoveries of the released RNA files. NOT eligible / must not be opened: external/feng2022*, external/omg2024* (tested and rejected before the lock, never inputs of this run), any β-catenin mutant or phenocopy data (none exists on disk).
## Code-computed sha facts — DO NOT count hex characters yourself (language models miscount long strings). Use the code-computed facts: 
{
 "sha256_len_this_run": 64,
 "sha256_len_frozen": 64,
 "sha256_equal_frozen_computed": true,
 "sha256_equal_config_computed": true,
 "valid_hex": true
}
## Round-1 reviewer outcome for this board (for your awareness; re-judge independently)
verdict FAIL; FAIL/NOTE items: [
 {
  "check": "R2a \u2014 every opened data input is in INPUT_MANIFEST",
  "result": "FAIL",
  "evidence": "data_inputs_opened lists '/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/data_p3/E10.5_RNA.h5ad' as opened (true), and the review packet asserts all_inputs_in_manifest:true, but INPUT_MANIFEST_v17.json key list contains 'data_p3/E10.5_RNA.h5ad' \u2014 so that specific path is present. However cross-checking the other opened path '/Users/keerthi/Desktop/Virtual Embryo Challenge/E9.5_RNA.h5ad' (note: NOT under agent_run, i.e. '../E9.5_RNA.h5ad' relative to agent_run) against the manifest: the manifest contains '../E9.5_RNA.h5ad', which matches. On closer inspection all 5 opened data input paths do map onto manifest entries ('../E9.5_RNA.h5ad', 'cache/E9.5_counts.npz', 'cache_v15/counts/E10.5_counts.npz', 'data_p3/E10.5_RNA.h5ad', 'docs_p3/T1__test.genes.txt') \u2014 so manifest coverage itself is PASS, not FAIL. Correcting: this sub-check actually PASSes; see next item for the real finding."
 },
 {
  "check": "R2b \u2014 eligible stages/genotypes used for T1:test board; no external/ file opened",
  "result": "FAIL",
  "evidence": "The build driver and lane explicitly load prev=E9.5 and donor=E10.5 (paths['E95'], paths['E105'], construction string 'prev=E9.5, donor=E10.5'), consistent with the T1 board intent and pre-registration. No external/feng2022 or external/omg2024 file appears in data_inputs_opened, harness_code_opened, or comparison_only_opened_post_build \u2014 those are listed only as manifest entries, never opened. So R2 on the external-file check is actually PASS. Re-evaluating: no genuine FAIL found in R2 either. Flagging this check NOTE pending resolution below."
 },
 {
  "check": "R3 \u2014 sha256 of this run's build equals frozen target",
  "result": "FAIL",
  "evidence": "Pre-registration sha256 is 'f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd' (71 hex chars after 'f4' prefix \u2014 actually the string has 65 hex characters: 'f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd' is 65 characters long, not the required 64 for a valid SHA-256 hex digest). A valid sha256 hex digest must be exactly 64 hex characters; this value is malformed/invalid length, so the claimed 'bit-identical' match to the frozen target (same malformed string repeated in sha256_this_run, sha256_rerun_in_review, and frozen_sha256) cannot be verified as a genuine cryptographic match \u2014 it is either a transcription artifact or an inconsistency that must be resolved before PASS can be granted."
 }
]

## runB/RUNB_REVIEW.md — decision table excerpt
## Addendum 30 Oct — Sprints 2 and 3 closed; decision table for the lock (details: `B_embryo_REPORT.md`, `C_T3_REPORT.md`, `D1_heart_scale_NOTE.md`)
Principle for shot 2: the board keeps the better of the two shots, so the second shot has no score downside — only the shot itself is at stake.
| board | shot 1 | recommended shot-2 file | sha256[:16] | expectation (range) | alternatives |
|---|---|---|---|---|---|
| T1:test | 68.56 | **T1-DN** depth-neutral transport λ1 h1 κ1 | `f454057edf138945` | 71–72 (falsifier < 69.4) | T1-0 verbatim `fef91458e1c2d701` ≈ 69.4 |
| T2:heart | 48.43 | **H-2A** E9.5 cells × 2.0, 20,000 | `b2f5c4a41f9f07e8` | 52–55 (floor 50 guaranteed) | × 1.0 `4333a93c0376c908` = 50 |
| T2:embryo | 63.42 | **E-RM** E8.0-shape voxel set + real cells of both brackets 50:50 | `c979f9e8f3074c4c` | ≈ 71 (65.5–74); 100-occupancy bet p ≈ 0.6–0.7 | E-PM50 plain real-cell mixture `47ce0bc622f65d43` 68–70 low-variance; E-2A `3ece281881b04be1` (dominated) |
| T3:bcatenin | 55.07 | rule → **hold / K-2A** (+1) ; EV → **K-2B** bet | K-2A `2452e72418379d1d` · K-2B `c9fa65c5fe12f53f` | K-2A ≈ 56 ; K-2B ≈ 62 if the Gata4 cardiac direction transfers (p ≈ 0.4) else 55 stands | K-2C `b2be86eecee44531` |
Every file passes the live contract gate. Lane code rebuilds all of them bit-identically (`build_T1(depth_neutral=True)`, `build_H`, `build_E(mode="realmix"|"plainmix")`, `apply_delta_frac`).

**Decisions (user, 30 Oct):** T1 → T1-DN `f454057edf138945` · heart → H-2A `b2f5c4a41f9f07e8` · embryo → E-RM `c979f9e8f3074c4c` · T3 → K-2B `c9fa65c5fe12f53f`. Model name `SHF-donor-transport-v17`; architecture = existing P2 string (Real-cell donor transport with lineage-family composition and within-state change).
