"""Governance-first summarisation of an OMG (Qiu et al. 2024) CELLxGENE subset, read from disk in chunks.

Only obs metadata is read first; every cell whose stage could fall in (E9.5, E14.0) is dropped (T1 window
(E9.5, E13.5] plus a margin). For the kept cells only, raw counts are read chunk by chunk and summarised into
log1p-CP10K pseudobulks per (stage, cell type). No individual cell from the window is ever read, and the
output holds only allowed-stage averages.

    uv run python -I harness_v4/omg_pseudobulk.py <raw.h5ad> <name>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from omg_prep import eday                                 # the fixed, conservative stage parser

OUT = ROOT / "external/omg_pb"
MAN = ROOT / "external/acquisition_manifest.json"


def main(raw, name, chunk=20000):
    a = ad.read_h5ad(raw, backed="r")
    obs = a.obs
    stage_cols = [c for c in obs.columns if any(k in c.lower() for k in ("stage", "day", "age", "time"))]
    ed = obs[stage_cols].apply(lambda r: eday(r.values), axis=1).to_numpy(dtype=float)
    assert np.nanmax(ed) < 25 and np.nanmin(ed) > 5, f"stage parse out of range {np.nanmin(ed)}-{np.nanmax(ed)}"
    if np.isnan(ed).any(): raise SystemExit(f"{int(np.isnan(ed).sum())} cells without a stage: refusing")
    keep = (ed <= 9.5) | (ed >= 14.0)
    ct = obs["cell_type"].astype(str).to_numpy() if "cell_type" in obs else np.array(["all"] * len(obs))
    rawX = a.raw.X if a.raw is not None else a.X
    var = a.raw.var if a.raw is not None else a.var
    genes = var["feature_name"].astype(str).to_numpy() if "feature_name" in var else np.asarray(var.index).astype(str)
    groups = pd.Series(list(zip(ed, ct)))
    gid = {g: i for i, g in enumerate(sorted(set(groups[keep])))}
    S = np.zeros((len(gid), len(genes)), np.float64); N = np.zeros(len(gid), np.int64)
    idx = np.where(keep)[0]
    for s in range(0, len(idx), chunk):
        rows = idx[s:s + chunk]
        X = sparse.csr_matrix(rawX[rows]).astype(np.float64)
        lib = np.asarray(X.sum(1)).ravel(); lib[lib == 0] = 1
        X = X.multiply(1e4 / lib[:, None]).tocsr(); X.data = np.log1p(X.data)
        g = np.array([gid[(ed[r], ct[r])] for r in rows])
        M = sparse.csr_matrix((np.ones(len(rows)), (g, np.arange(len(rows)))), shape=(len(gid), len(rows)))
        S += np.asarray((M @ X).todense()); N += np.bincount(g, minlength=len(gid))
        print(f"{name}: {min(s + chunk, len(idx))}/{len(idx)} kept cells summarised", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    keys = sorted(gid, key=gid.get)
    np.savez_compressed(OUT / f"{name}.npz", pb=(S / np.maximum(N, 1)[:, None]).astype(np.float32), n=N,
                        eday=np.array([k[0] for k in keys]), cell_type=np.array([k[1] for k in keys]), genes=genes)
    kept = pd.Series(ed[keep]).value_counts().sort_index(); removed = pd.Series(ed[~keep]).value_counts().sort_index()
    man = json.loads(MAN.read_text())
    man.setdefault("additional_sources", []).append({
        "source": f"Qiu C. et al. 2024 Nature (OMG, sci-RNA-seq3), CELLxGENE subset '{name}'",
        "kept_cells_by_eday": {str(k): int(v) for k, v in kept.items()},
        "removed_cells_by_eday": {str(k): int(v) for k, v in removed.items()},
        "rule": "cells at E9.75-E13.75 never read; kept <= E9.5 and >= E14.0; only per-(stage, cell type) pseudobulks stored",
        "use": "cross-dataset lineage ladders (clock signal) and late direction; no cell enters a prediction"})
    MAN.write_text(json.dumps(man, indent=1))
    print(f"{name}: kept {int(keep.sum())}, removed {int((~keep).sum())}, groups {len(gid)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
