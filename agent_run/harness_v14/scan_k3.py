"""Feasibility scan for round-2 pseudobulk targets on the D1_seed2 cells (no files written)."""
import sys, json, re; sys.path.insert(0, '.')
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd
from scipy.stats import spearmanr
import data6, t1v6
P = data6.PATHS; pbm = lambda X: np.asarray(X.mean(0), dtype=np.float64).ravel()
A85, A95 = ad.read_h5ad(P["E85"]), ad.read_h5ad(P["E95"])
genes = np.array(A95.var_names); sex = np.isin(genes, data6.SEX_GENES)
X85, X95 = sp.csr_matrix(A85.X), sp.csr_matrix(A95.X); pb85, pb95 = pbm(X85), pbm(X95)
d01 = pb95 - pb85; d01[sex] = 0
l85, l95 = A85.obs.celltype.astype(str).values, A95.obs.celltype.astype(str).values
shared = sorted(set(l85) & set(l95)); w95 = pd.Series(l95).value_counts(normalize=True); ws = w95[shared] / w95[shared].sum()
M = lambda X, l, t: pbm(X[np.where(l == t)[0]])
resid = sum(ws[t] * (M(X95, l95, t) - M(X85, l85, t)) for t in shared); resid[sex] = 0
S = ad.read_h5ad("out/round1/D1_seed2.h5ad"); C, _ = data6.recover_counts(S.X)
pb56 = pbm(ad.read_h5ad(P["sub5646"]).X); cur = pbm(S.X); Dk = cur - pb56; d56 = pb56 - pb95
det = np.asarray((C > 0).mean(0)).ravel()
e = pb95 > 0
# smooth expression-level trend of the CURRENT delta (what the cells can carry), binned medians in pb95
cd = cur - pb95
bins = np.quantile(pb95[e], np.linspace(0, 1, 41)); bi = np.clip(np.digitize(pb95, bins) - 1, 0, 39)
trend = np.zeros_like(pb95)
for b in range(40):
    s = e & (bi == b); trend[s] = np.median(cd[s]) if s.any() else 0
trend[~e] = 0
rows = []
for bio_name, bio in (("d01", d01), ("resid", resid)):
    bins_b = np.zeros_like(bio)
    for b in range(40):
        s = e & (bi == b); bins_b[s] = np.median(bio[s]) if s.any() else 0
    for mode in ("abs", "trend"):
        for scale in (1.0, 1.5):
            for thr in (0.01, 0.05):
                if mode == "abs":
                    tgt = pb95 + scale * bio + Dk
                else:   # keep the cells' own expression-level trend, replace gene-specific residual
                    tgt = pb95 + trend + scale * (bio - bins_b)
                free = det >= thr
                tgt = np.where(free, tgt, cur)
                X, info = t1v6.k3_correct(C, tgt, tol=1e-4, newton=1, omega=1.8, max_iter=200)
                pb = pbm(X); d = pb - pb95
                rows.append(dict(bio=bio_name, mode=mode, scale=scale, thr=thr, n_capped=info["n_capped"],
                                 err_frac=float(np.abs(pb - tgt).mean() / np.std(tgt - pb95)),
                                 rho=float(spearmanr(d[e], pb95[e]).correlation), n25=int((np.abs(d) >= .25).sum()),
                                 corr_bio=float(np.corrcoef(d - trend, bio)[0, 1]),
                                 top1pct_delta=float(d[pb95 >= np.quantile(pb95[e], .99)].mean())))
                print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items()}), flush=True)
pd.DataFrame(rows).to_csv("out/round2/k3_scan.csv", index=False)
