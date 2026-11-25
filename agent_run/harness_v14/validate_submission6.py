"""File-contract gate (Section 9): official veckit loader (allow_reorder=False) + independent assertions.

    python validate_submission6.py <genes.txt> <sub1.h5ad> [<sub2.h5ad> ...] --out format_validation.json
"""
import sys, os, json, hashlib, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "veckit_src"))
import numpy as np, scipy.sparse as sp, anndata as ad
import score_h5ad as S


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""):
            h.update(c)
    return h.hexdigest()


def check(genes, path):
    res = dict(file=os.path.basename(path), sha256=sha256(path), bytes=os.path.getsize(path))
    checks = {}
    try:
        X, C, ct, a = S._prediction(__import__("pathlib").Path(path), genes, need_coords=False, allow_reorder=False)
        checks["veckit_loader_allow_reorder_False"] = True
    except Exception as e:
        checks["veckit_loader_allow_reorder_False"] = f"FAIL: {e}"
        res["checks"] = checks; res["pass"] = False
        return res
    A = ad.read_h5ad(path)
    Xr = A.X
    checks["n_cells_5000"] = A.n_obs == 5000
    checks["n_cells_within_1000_5118"] = 1000 <= A.n_obs <= 5118
    checks["n_genes_32285"] = A.n_vars == 32285
    checks["var_names_equal_panel_elementwise"] = list(map(str, A.var_names)) == list(genes)
    checks["X_dtype_float32"] = str(Xr.dtype) == "float32"
    checks["X_2d"] = Xr.ndim == 2
    D = Xr.toarray() if sp.issparse(Xr) else np.asarray(Xr)
    checks["finite"] = bool(np.isfinite(D).all())
    checks["non_negative"] = bool((D >= 0).all())
    rs = np.expm1(D.astype(np.float64)).sum(1)
    checks["expm1_row_sums_1e4_within_1e-3_rel"] = bool(np.abs(rs / 1e4 - 1).max() < 1e-3)
    res["expm1_row_sum_max_rel_dev"] = float(np.abs(rs / 1e4 - 1).max())
    checks["no_obsm"] = len(A.obsm.keys()) == 0
    checks["no_spatial_3D"] = "spatial_3D" not in A.obsm
    checks["not_raw_counts"] = bool(D.max() < 20 and not np.allclose(D[D > 0][:1000], np.round(D[D > 0][:1000])))
    res["genes_per_cell_mean"] = float((D > 0).sum(1).mean())
    res["frac_zero"] = float((D == 0).mean())
    res["checks"] = checks
    res["pass"] = all(v is True for v in checks.values())
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("genes"); ap.add_argument("subs", nargs="+"); ap.add_argument("--out", default="format_validation.json")
    ap.add_argument("--veckit_commit", default="46d41e63f42a9aab815db20b742feeccd249cb17")
    a = ap.parse_args()
    genes = [l.strip() for l in open(a.genes) if l.strip()]
    out = dict(veckit_commit=a.veckit_commit, panel_sha256=sha256(a.genes), results=[check(genes, p) for p in a.subs])
    out["all_pass"] = all(r["pass"] for r in out["results"])
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps({r["file"]: r["pass"] for r in out["results"]}), "all_pass=", out["all_pass"])
