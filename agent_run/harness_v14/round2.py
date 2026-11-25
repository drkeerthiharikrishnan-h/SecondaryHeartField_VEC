"""Round 2 candidates (v8 continuation, after the human-relayed D1_seed2 board score 57.31).

    python round2.py --out out/round2

Diagnosis (decision_log D07): DE metrics read only the pseudobulk. The D1_seed2 pseudobulk delta vs E9.5 =
(expression-level trend carried by the cells: depth term + LS-WOT dispersion; top-1% genes -0.185) + (gene-specific
residual inherited from the 56.46 generator, incl. its E8.5->E9.5 composition extrapolation). Under exact CP10K rows the
trend cannot be removed (scan_k3.py: 'abs' targets cap ~5k genes, error 8-15%), so every candidate KEEPS the cells' own
binned trend and replaces only the gene-specific residual:

    target_g = pb95_g + trend_cells(pb95_g) + s * (bio_g - trend_bio(pb95_g)),   corrected genes: detection >= 5%

  TA    bio = d01 = pb E9.5 - pb E8.5                      s 1.0   (linear extrapolation incl. composition)
  TB    bio = resid = sum_t w_t (M95_t - M85_t), 11 shared cell types, w = E9.5 shares   s 1.0  (within-type only)
  TB15  as TB, s 1.5                                               (forward magnitude, F3)
  TBc   as TB, technical genes (Rpl*/Rps*/mt-*/Gm<digits>/*-rs<digits>) set to 0 change   (batch-gene filter)
  LTB   as TB on 56.46 cells thinned at kappa 0.63 only outside the top-3000 E9.5-mean genes (seed 12)  (depth pattern)
Cells: D1_seed2 (56.46 file thinned kappa 0.63, seed 12) unless stated; K3 rescales nonzero values gene-wise only.
"""
import os, sys, json, argparse, hashlib, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd
from scipy.stats import spearmanr
import data6, t1v6

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out/round2")
ap.add_argument("--d1s2", default="out/round1/D1_seed2.h5ad"); ap.add_argument("--thr", type=float, default=0.05)
ap.add_argument("--ntop", type=int, default=3000); ap.add_argument("--only_ltb", type=int, default=0); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
P = data6.PATHS; pbm = lambda X: np.asarray(X.mean(0), dtype=np.float64).ravel()
A85, A95 = ad.read_h5ad(P["E85"]), ad.read_h5ad(P["E95"])
genes = np.array(A95.var_names); sex = np.isin(genes, data6.SEX_GENES)
X85, X95 = sp.csr_matrix(A85.X), sp.csr_matrix(A95.X); pb85, pb95 = pbm(X85), pbm(X95)
d01 = pb95 - pb85; d01[sex] = 0
l85, l95 = A85.obs.celltype.astype(str).values, A95.obs.celltype.astype(str).values
shared = sorted(set(l85) & set(l95)); w95 = pd.Series(l95).value_counts(normalize=True); ws = w95[shared] / w95[shared].sum()
M = lambda X, l, t: pbm(X[np.where(l == t)[0]])
resid = sum(ws[t] * (M(X95, l95, t) - M(X85, l85, t)) for t in shared); resid[sex] = 0
tech = np.array([bool(re.match(r"^(Rpl\d|Rps\d|mt-|Gm\d+$)", g) or re.search(r"-rs\d+$", g)) for g in genes])
resid_c = resid.copy(); resid_c[tech] = 0
e = pb95 > 0
edges = np.quantile(pb95[e], np.linspace(0, 1, 41)); bi = np.clip(np.digitize(pb95, edges) - 1, 0, 39)

def binned(v):
    out = np.zeros_like(v)
    for b in range(40):
        s = e & (bi == b)
        if s.any(): out[s] = np.median(v[s])
    return out

def build(name, C, obs, var, bio, s, method):
    cur = pbm(data6.to_log(C)); trend = binned(cur - pb95)
    det = np.asarray((C > 0).mean(0)).ravel(); free = det >= a.thr
    tgt = np.where(free, pb95 + trend + s * (bio - binned(bio)), cur)
    X, info = t1v6.k3_correct(C, tgt, tol=1e-4, newton=1, omega=1.8, max_iter=400)
    out = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), obs=obs.copy(), var=var.copy()); out.uns["method"] = method
    fp = os.path.join(a.out, f"{name}.h5ad"); out.write_h5ad(fp)
    pb = pbm(out.X); d = pb - pb95
    rep = dict(name=name, method=method, sha256=hashlib.sha256(open(fp, "rb").read()).hexdigest(),
               F2_spearman=float(spearmanr(d[e], pb95[e]).correlation), F2_n25=int((np.abs(d) >= .25).sum()),
               pb_target_err_frac_of_delta_sd=float(np.abs(pb - tgt).mean() / np.std(tgt - pb95)),
               corr_residual_vs_bio=float(np.corrcoef(d - trend, bio)[0, 1]), fwd_slope=float(d @ d01 / (d01 @ d01)),
               top1pct_delta=float(d[pb95 >= np.quantile(pb95[e], .99)].mean()),
               genes_per_cell=float(np.diff(out.X.indptr).mean()), n_corrected=int(free.sum()), k3=info)
    rep["F2_pass"] = bool(abs(rep["F2_spearman"]) < 0.3 and rep["F2_n25"] >= 30)
    rep["err_pass"] = bool(rep["pb_target_err_frac_of_delta_sd"] < 0.05)
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rep.items() if k not in ("method", "k3")}), flush=True)
    return rep

S = ad.read_h5ad(a.d1s2); C, _ = data6.recover_counts(S.X)
reps = [] if a.only_ltb else [build("TA", C, S.obs, S.var, d01, 1.0, "D1_seed2 cells; residual <- d01 (s 1.0); cells' own trend kept"),
        build("TB", C, S.obs, S.var, resid, 1.0, "D1_seed2 cells; residual <- within-type resid (s 1.0); cells' own trend kept"),
        build("TB15", C, S.obs, S.var, resid, 1.5, "D1_seed2 cells; residual <- within-type resid (s 1.5); cells' own trend kept"),
        build("TBc", C, S.obs, S.var, resid_c, 1.0, "D1_seed2 cells; residual <- within-type resid, technical genes 0 (s 1.0)")]
B = ad.read_h5ad(P["sub5646"])
C95, _ = data6.recover_counts(X95); L = np.asarray(C95.sum(1)).ravel()
idx = pd.Index(A95.obs_names).get_indexer(B.obs["donor_cell"].astype(str).values); assert (idx >= 0).all()
XB = B.X.toarray() if sp.issparse(B.X) else np.asarray(B.X)
rng = np.random.default_rng(12)
Cf = np.expm1(XB.astype(np.float64)) / 1e4 * L[idx][:, None]
fl = np.floor(Cf); Cr = fl + (rng.random(Cf.shape) < (Cf - fl)); Cr = np.where(Cf > 0, np.maximum(Cr, 1.0), 0.0)
top = np.argsort(-pb95)[:a.ntop]; low = np.ones(len(genes), bool); low[top] = False
Cr[:, low] = rng.binomial(Cr[:, low].astype(np.int64), 0.63); assert (Cr.sum(1) > 0).all()
CL = sp.csr_matrix(Cr); del Cf, fl, Cr
reps.append(build("LTB" if a.ntop == 3000 else f"LTB{a.ntop}", CL, B.obs, B.var, resid, 1.0, f"56.46 cells thinned kappa 0.63 outside top-{a.ntop} genes (seed 12); residual <- within-type resid (s 1.0)"))
diag = dict(n_technical=int(tech.sum()), shared_types=shared, corr_d01_resid=float(np.corrcoef(d01, resid)[0, 1]),
            top_up_resid=dict(zip(genes[np.argsort(-resid)[:20]], np.sort(resid)[::-1][:20].round(3))),
            top_dn_resid=dict(zip(genes[np.argsort(resid)[:20]], np.sort(resid)[:20].round(3))))
json.dump(dict(diag=diag, candidates=reps), open(os.path.join(a.out, "round2_report.json" if not a.only_ltb else f"ltb_{a.ntop}_report.json"), "w"), indent=1, default=str)
