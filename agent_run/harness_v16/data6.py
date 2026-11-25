"""data6 -- loading, exact UMI-count recovery, normalisation and proxy-board construction."""
from __future__ import annotations
import json, os
import numpy as np
import scipy.sparse as sp
import anndata as ad

HERE = os.path.dirname(os.path.abspath(__file__))
PATHS = json.load(open(os.path.join(HERE, "paths.json")))
SEX_GENES = ["Xist", "Tsix", "Ddx3y", "Eif2s3y", "Kdm5d", "Uty"]


def recover_counts(Xlog):
    """log1p(CP10K) -> integer UMI counts. Per cell, 1 UMI = expm1(min nonzero); counts = expm1(x)/unit.
    Stored explicit zeros are dropped first. Returns (counts CSR float64, max |c-round(c)|)."""
    M = sp.csr_matrix(Xlog, dtype=np.float64, copy=True)
    M.data = np.expm1(M.data)
    M.data[M.data < 1e-9] = 0
    M.eliminate_zeros()
    nnz_row = np.diff(M.indptr)
    assert (nnz_row > 0).all(), "empty cell"
    u = np.minimum.reduceat(M.data, M.indptr[:-1])
    rows = np.repeat(np.arange(M.shape[0]), nnz_row)
    c = M.data / u[rows]
    err = float(np.abs(c - np.round(c)).max())
    M.data = np.round(c)
    return M, err


def to_log(C, target=1e4):
    """counts -> log1p(CP10K) float32 CSR (row sums of expm1 exactly `target`)."""
    C = sp.csr_matrix(C)
    s = np.asarray(C.sum(1)).ravel()
    L = sp.diags(target / np.maximum(s, 1e-12)) @ C
    L = sp.csr_matrix(L, dtype=np.float64)
    L.data = np.log1p(L.data)
    return L.astype(np.float32)


def load_challenge():
    out = {}
    for st, key in (("E8.5", "E85"), ("E9.5", "E95")):
        A = ad.read_h5ad(PATHS[key])
        C, err = recover_counts(A.X)
        out[st] = dict(C=C, lab=A.obs["celltype"].astype(str).values, err=err,
                       obs_names=A.obs_names.values, genes=np.array(A.var_names))
    return out


def load_ext():
    A = ad.read_h5ad(PATHS["ext"])
    C = sp.csr_matrix(A.X, dtype=np.float64)
    return C, A.obs.copy(), np.array(A.var_names)


def load_desoysa():
    A = ad.read_h5ad(PATHS["deSoysa2019_WT_panel.h5ad"])
    C, err = recover_counts(A.X)
    return C, A.obs.copy(), np.array(A.var_names), err


# (name, source, (t0 filter), (t1 filter), (t2 filter), horizon h = (t2-t1)/(t1-t0))
BOARDS = {
    "med_8.75-9.0-9.25":   ("ext", ("E8.75", "Medial section"), ("E9.0", "Medial section"), ("E9.25", "Medial section"), 1.0),
    "med_9.0-9.25-9.5":    ("ext", ("E9.0", "Medial section"), ("E9.25", "Medial section"), ("E9.5", "Medial section"), 1.0),
    "med_8.75-9.0-9.5":    ("ext", ("E8.75", "Medial section"), ("E9.0", "Medial section"), ("E9.5", "Medial section"), 2.0),
    "ant8.5-med9.0-med9.5": ("ext", ("E8.5", "Anterior"), ("E9.0", "Medial section"), ("E9.5", "Medial section"), 1.0),
    "pooled_7.5-8.0-8.5":  ("ext", ("E7.5", "Pooled"), ("E8.0", "Pooled"), ("E8.5", "Pooled"), 1.0),
    "EP_8.5-8.75-9.0":     ("ext", ("E8.5", "EP"), ("E8.75", "EP"), ("E9.0", "EP"), 1.0),
    "deSoysa_7.75-8.25-9.25": ("des", ("E7.75",), ("E8.25",), ("E9.25",), 2.0),
}


def board_indices(obs, spec):
    st = obs["stage"].astype(str).values
    if len(spec) == 2:
        an = obs["anatomy"].astype(str).values
        return np.where((st == spec[0]) & (an == spec[1]))[0]
    return np.where(st == spec[0])[0]


def sample_board(n1, n2, seed, n_ref=1706, n_true=1249):
    """Regime A (as on the live board, where ref = ~10% of the released E9.5): ref is a subsample of t1,
    and the generator fits on ALL t1 cells. Truth and a disjoint ceiling sample come from t2."""
    rng = np.random.default_rng(1000 + seed)
    ref = rng.choice(n1, min(n_ref, n1 // 3), replace=False)
    perm = rng.permutation(n2)
    tru = perm[:n_true]
    ceil = perm[n_true:2 * n_true]
    return ref, tru, ceil
