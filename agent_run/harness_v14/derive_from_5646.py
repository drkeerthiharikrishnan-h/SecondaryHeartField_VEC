"""Apply K4 (and optionally a depth-neutral K3) to the EXACT board-scored 56.46 file (fccf00fb), so the new
file differs from a known board point in one knob only.

    python derive_from_5646.py --kappa 0.63 --k3 none    --out cand/D1   # thinning only
    python derive_from_5646.py --kappa 0.63 --k3 neutral --out cand/D2   # thinning + pb restored to pb(56.46)
Counts: each 56.46 cell is a transformed real E9.5 donor cell (obs.donor_cell); its CP10K values are
rescaled to the donor's UMI total and stochastically rounded (positive entries >= 1), then thinned.
"""
import os, sys, json, argparse, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd
import data6, t1v6

ap = argparse.ArgumentParser(); ap.add_argument("--kappa", type=float, default=0.63)
ap.add_argument("--k3", choices=["none", "neutral", "forward"], default="none")
ap.add_argument("--c", type=float, default=0.0, help="forward: target = pb(thinned 56.46) + c*(pb E9.5 - pb E8.5)"); ap.add_argument("--seed", type=int, default=11)
ap.add_argument("--out", required=True); a = ap.parse_args()
P = data6.PATHS
S = ad.read_h5ad(P["sub5646"]); A95 = ad.read_h5ad(P["E95"], backed="r")
C95, _ = data6.recover_counts(ad.read_h5ad(P["E95"]).X)
L = np.asarray(C95.sum(1)).ravel()
idx = pd.Index(A95.obs_names).get_indexer(S.obs["donor_cell"].astype(str).values); assert (idx >= 0).all()
X = S.X.toarray() if sp.issparse(S.X) else np.asarray(S.X)
rng = np.random.default_rng(a.seed)
Cf = np.expm1(X.astype(np.float64)) / 1e4 * L[idx][:, None]
fl = np.floor(Cf); Cr = fl + (rng.random(Cf.shape) < (Cf - fl)); Cr = np.where(Cf > 0, np.maximum(Cr, 1.0), 0.0)
C = sp.csr_matrix(Cr); del Cf, fl, Cr
pbA = np.asarray(X.mean(0), dtype=np.float64).ravel()
Cd = t1v6.depth_transform(C, a.kappa, rng) if a.kappa < 1 else C
if a.k3 == "forward":
    # gene-specific shift ON TOP of the thinned file's own pseudobulk (depth term kept -> feasible under CP10K)
    C85, _ = data6.recover_counts(ad.read_h5ad(P["E85"]).X)
    pb85 = np.asarray(data6.to_log(C85).mean(0), dtype=np.float64).ravel()
    pb95 = np.asarray(data6.to_log(C95).mean(0), dtype=np.float64).ravel()
    d01 = pb95 - pb85
    sex = np.isin(np.array(S.var_names), data6.SEX_GENES); d01[sex] = 0.0
    base = np.asarray(data6.to_log(Cd).mean(0), dtype=np.float64).ravel()
    Xo, info = t1v6.k3_correct(Cd, base + a.c * d01, tol=1e-4, newton=1, omega=1.8, max_iter=400)
elif a.k3 == "neutral":
    Xo, info = t1v6.k3_correct(Cd, pbA, tol=1e-4, newton=1, omega=1.8, max_iter=400)
else:
    Xo, info = data6.to_log(Cd), None
os.makedirs(a.out, exist_ok=True)
out = ad.AnnData(X=sp.csr_matrix(Xo, dtype=np.float32), obs=S.obs.copy(), var=S.var.copy())
out.uns["method"] = f"56.46 file fccf00fb + K4 kappa {a.kappa} + K3 {a.k3}"
fp = os.path.join(a.out, "submission_E10.5.h5ad"); out.write_h5ad(fp)
pb = np.asarray(Xo.mean(0), dtype=np.float64).ravel()
rep = dict(source="fccf00fb-dff1-4935-a58b-6d57cb4f3b2f", kappa=a.kappa, k3=a.k3, c=a.c, seed=a.seed, k3_info=info,
           genes_per_cell=float(np.diff(sp.csr_matrix(Xo).indptr).mean()), genes_per_cell_5646=float((X > 0).sum(1).mean()),
           pb_max_abs_diff_vs_5646=float(np.abs(pb - pbA).max()),
           sha256=hashlib.sha256(open(fp, "rb").read()).hexdigest())
json.dump(rep, open(os.path.join(a.out, "generation_report_E10.5.json"), "w"), indent=1, default=str)
print(json.dumps({k: rep[k] for k in ["kappa", "k3", "genes_per_cell", "genes_per_cell_5646", "pb_max_abs_diff_vs_5646", "sha256"]}))
