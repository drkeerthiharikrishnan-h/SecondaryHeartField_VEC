"""late_data -- eligible late-endpoint loaders. Protected samples are removed by SAMPLE ID before any expression
row is read (backed-mode obs filter, then row slice)."""
from __future__ import annotations
import json, os
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
import data6

HERE = os.path.dirname(os.path.abspath(__file__))


def load_feng_e145(panel, log=None):
    """Feng et al. 2022 HeartMat (GSE193346; CELLxGENE harmonised, Drop-seq): donor_id HeartMat_E14.5_r* AND
    stage_day == 'E14' only. Returns counts (cells x Feng genes), labels, Feng->panel index, report."""
    A = ad.read_h5ad(data6.PATHS["feng2022"], backed="r")
    ob = A.obs
    m = ob["donor_id"].astype(str).str.contains("_E14.5_").values & (ob["stage_day"].astype(str).values == "E14")
    ts = ob["development_stage"].astype(str).values[m]
    assert set(ts) == {"Theiler stage 22"}, set(ts)
    idx = np.where(m)[0]
    rep = dict(source="FENG2022_HEARTMAT", n_total=int(A.n_obs), n_kept=int(len(idx)), n_removed=int(A.n_obs - len(idx)),
               donors_kept=sorted(set(ob["donor_id"].astype(str).values[m])), development_stage_kept=sorted(set(ts)))
    X = sp.csr_matrix(A.X[idx])
    C, err = data6.recover_counts(X)
    rep["count_recovery_max_err"] = err
    rep["median_umi"] = float(np.median(np.asarray(C.sum(1)).ravel()))
    lab = ob["cell_type"].astype(str).values[idx]
    f2p = pd.Index(panel).get_indexer(A.var_names.astype(str))
    rep["genes"] = int(len(f2p)); rep["genes_mapped_to_panel"] = int((f2p >= 0).sum())
    if log:
        json.dump(rep, open(log, "w"), indent=1)
    return C, lab, f2p, rep
