"""F2 gate: depth-term diagnostics of a candidate's pseudobulk delta vs the E9.5 reference.

    python f2_stats.py <sub.h5ad> [<sub2.h5ad> ...] --out f2.json

delta_g = pb(candidate)_g - pb(E9.5 released)_g (pseudobulk = mean log1p(CP10K), float64).
Pass requires |Spearman(delta, pb_ref)| < 0.3 on expressed genes (pb_ref>0 or pb_pred>0) and
>= 30 genes with |delta| >= 0.25. Sex genes are reported separately (not excluded).
"""
import os, sys, json, argparse, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, scipy.sparse as sp, anndata as ad
from scipy.stats import spearmanr
import data6

def pb(X):
    return np.asarray(X.mean(0), dtype=np.float64).ravel()

def stats(path, pb_ref, genes, pb85=None):
    A = ad.read_h5ad(path)
    assert list(map(str, A.var_names)) == list(genes)
    p = pb(A.X); d = p - pb_ref
    expr = (pb_ref > 0) | (p > 0)
    rho_e = float(spearmanr(d[expr], pb_ref[expr]).correlation)
    rho_a = float(spearmanr(d, pb_ref).correlation)
    n25 = int((np.abs(d) >= 0.25).sum())
    out = dict(file=os.path.basename(path), n_cells=int(A.n_obs),
               spearman_delta_pbref_expressed=round(rho_e, 4), spearman_delta_pbref_all=round(rho_a, 4),
               n_genes_absdelta_ge_0p25=n25, delta_sd=float(d.std()), delta_mean_expressed=float(d[expr].mean()),
               genes_per_cell=float(np.diff(sp.csr_matrix(A.X).indptr).mean()),
               F2_pass=bool(abs(rho_e) < 0.3 and n25 >= 30))
    if pb85 is not None:
        d01 = pb_ref - pb85
        out["forward_slope_on_E95_minus_E85"] = float(d @ d01 / (d01 @ d01))
    top = np.argsort(-np.abs(d))[:10]
    out["top10_absdelta"] = {str(genes[i]): round(float(d[i]), 3) for i in top}
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("subs", nargs="+"); ap.add_argument("--out", default="f2.json")
    a = ap.parse_args()
    genes = [l.strip() for l in open(data6.PATHS["genes"]) if l.strip()]
    pb_ref = pb(ad.read_h5ad(data6.PATHS["E95"]).X)
    pb85 = pb(ad.read_h5ad(data6.PATHS["E85"]).X)
    res = [stats(p, pb_ref, genes, pb85) for p in a.subs]
    json.dump(res, open(a.out, "w"), indent=1)
    for r in res:
        print(json.dumps({k: r[k] for k in ("file", "spearman_delta_pbref_expressed", "n_genes_absdelta_ge_0p25", "forward_slope_on_E95_minus_E85", "F2_pass")}))
