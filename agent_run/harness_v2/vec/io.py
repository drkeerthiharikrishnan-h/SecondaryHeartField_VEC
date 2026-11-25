"""Data loading, count recovery and submission writing for Task 1.

Released stages are log1p(CP10K). Raw counts are recovered per cell from the smallest nonzero value,
which corresponds to a count of 1: L = 1e4 / expm1(min_nonzero), counts = round(expm1(x) * L / 1e4).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse

ROOT = Path(__file__).resolve().parents[2]          # agent_run/
DATA = ROOT.parent                                   # challenge folder with the released h5ad files
CACHE = ROOT / "cache"
PANEL = ROOT / "docs" / "T1__val.genes.txt"


def panel() -> list[str]:
    return PANEL.read_text().split("\n")[:-1] if PANEL.read_text().endswith("\n") else PANEL.read_text().split("\n")


def sha256(path, n=1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(n):
            h.update(chunk)
    return h.hexdigest()


def load_stage(stage: str):
    """Return (counts CSR int32, celltype array, obs_names, var_names) for a released stage, cached."""
    CACHE.mkdir(exist_ok=True)
    cp = CACHE / f"{stage}_counts.npz"
    meta = CACHE / f"{stage}_meta.csv"
    if cp.exists() and meta.exists():
        C = sparse.load_npz(cp).tocsr()
        m = pd.read_csv(meta, index_col=0)
        return C, m["celltype"].to_numpy(), m.index.to_numpy(), np.array(panel())
    a = ad.read_h5ad(DATA / f"{stage}_RNA.h5ad")
    assert list(a.var_names) == panel(), "released var order differs from the published T1 panel"
    X = sparse.csr_matrix(a.X, dtype=np.float32)
    X.eliminate_zeros()
    X.sort_indices()
    ex = np.expm1(X.data.astype(np.float64))
    row = np.repeat(np.arange(X.shape[0]), np.diff(X.indptr))
    mn = np.full(X.shape[0], np.inf)
    np.minimum.at(mn, row, ex)
    L = 1e4 / mn
    cnt = np.rint(ex * L[row] / 1e4).astype(np.int32)
    cnt[cnt < 1] = 1
    C = sparse.csr_matrix((cnt, X.indices.copy(), X.indptr.copy()), shape=X.shape)
    # round-trip check: re-normalising the recovered counts must reproduce the release
    rec = np.log1p(C.data / np.repeat(np.asarray(C.sum(1)).ravel(), np.diff(C.indptr)) * 1e4)
    err = float(np.abs(rec - X.data).max())
    sparse.save_npz(cp, C)
    pd.DataFrame({"celltype": a.obs["celltype"].astype(str).to_numpy()}, index=a.obs_names).to_csv(meta)
    (CACHE / f"{stage}_recovery.json").write_text(json.dumps({"max_abs_err_log": err, "median_libsize": float(np.median(L))}))
    return C, a.obs["celltype"].astype(str).to_numpy(), a.obs_names.to_numpy(), a.var_names.to_numpy()


def lognorm(C) -> sparse.csr_matrix:
    """log1p(CP10K) of a counts CSR, rows summing to exactly 1e4 before the log."""
    C = sparse.csr_matrix(C, dtype=np.float64)
    rs = np.asarray(C.sum(1)).ravel()
    rs[rs == 0] = 1
    X = C.multiply(1e4 / rs[:, None]).tocsr()
    X.data = np.log1p(X.data)
    return X.astype(np.float32)


def write_submission(X, path, celltype=None, donor=None):
    X = sparse.csr_matrix(X, dtype=np.float32)
    assert X.shape[1] == len(panel())
    assert np.isfinite(X.data).all() and (X.data >= 0).all()
    obs = pd.DataFrame(index=[f"pred_{i}" for i in range(X.shape[0])])
    if donor is not None:
        obs["donor_cell"] = np.asarray(donor).astype(str)
    a = ad.AnnData(X=X, obs=obs, var=pd.DataFrame(index=panel()))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    a.write_h5ad(path)
    return sha256(path)
