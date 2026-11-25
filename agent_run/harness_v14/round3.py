"""Round 3 (after the human-relayed round-2 scores; decision_log D08). Native emission only -- NO pseudobulk (K3)
correction, because round 2 showed gene-wise value rescaling costs 1-3 MMD and CSS skill points.

    python round3.py --out out/round3

R1     v6 LS-WOT rebuild, lambda 1.0, 56.46 per-family rates, kappa 0.63 thinning, native means, emission seed 7
R125   as R1, lambda 1.25            (same fit, same seed: one knob vs R1)
R15    as R1, lambda 1.5
K055   56.46 file thinned at kappa 0.55 (derive_from_5646 recipe, seed 12): kappa curvature with D1_seed2 (0.63), D6 (0.75)
Every emitted cell is a transformed real E9.5 cell.
"""
import os, sys, json, argparse, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd
from scipy.stats import spearmanr
import data6, t1v6, vemodel

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out/round3"); ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--lams", default="1.0,1.25,1.5"); ap.add_argument("--kappa", type=float, default=0.63); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True); t0 = time.time()
P = data6.PATHS; pbm = lambda X: np.asarray(X.mean(0), dtype=np.float64).ravel()
panel = [l.strip() for l in open(P["genes"]) if l.strip()]
CH = data6.load_challenge()
pb95 = pbm(data6.to_log(CH["E9.5"]["C"])); pb85 = pbm(data6.to_log(CH["E8.5"]["C"])); d01 = pb95 - pb85
e = pb95 > 0

def report(name, X, method, extra=None):
    fp = os.path.join(a.out, f"{name}.h5ad")
    pb = pbm(X); d = pb - pb95
    rep = dict(name=name, method=method, sha256=hashlib.sha256(open(fp, "rb").read()).hexdigest(),
               F2_spearman=float(spearmanr(d[e], pb95[e]).correlation), F2_n25=int((np.abs(d) >= .25).sum()),
               fwd_slope=float(d @ d01 / (d01 @ d01)), top1pct_delta=float(d[pb95 >= np.quantile(pb95[e], .99)].mean()),
               genes_per_cell=float(np.diff(sp.csr_matrix(X).indptr).mean()), **(extra or {}))
    rep["F2_pass"] = bool(abs(rep["F2_spearman"]) < 0.3 and rep["F2_n25"] >= 30)
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rep.items() if k != "method"}), flush=True)
    return rep

reps = []
# ---- K055 (cheap; no fit needed)
S = ad.read_h5ad(P["sub5646"]); A95 = ad.read_h5ad(P["E95"], backed="r")
C95 = CH["E9.5"]["C"]; L = np.asarray(C95.sum(1)).ravel()
idx = pd.Index(A95.obs_names).get_indexer(S.obs["donor_cell"].astype(str).values); assert (idx >= 0).all()
XS = S.X.toarray() if sp.issparse(S.X) else np.asarray(S.X)
rng = np.random.default_rng(12)
Cf = np.expm1(XS.astype(np.float64)) / 1e4 * L[idx][:, None]
fl = np.floor(Cf); Cr = fl + (rng.random(Cf.shape) < (Cf - fl)); Cr = np.where(Cf > 0, np.maximum(Cr, 1.0), 0.0)
Cd = t1v6.depth_transform(sp.csr_matrix(Cr), 0.55, rng); del Cf, fl, Cr
XK = data6.to_log(Cd)
out = ad.AnnData(X=sp.csr_matrix(XK, dtype=np.float32), obs=S.obs.copy(), var=S.var.copy()); out.uns["method"] = "56.46 file fccf00fb + K4 kappa 0.55 + K3 none (seed 12)"
out.write_h5ad(os.path.join(a.out, "K055.h5ad")); reps.append(report("K055", XK, out.uns["method"], dict(kappa=0.55, seed=12)))
# ---- LS-WOT rebuilds (one fit, one emission seed, lambda swept)
fit = t1v6.Fit(CH["E8.5"]["C"], CH["E9.5"]["C"], CH["E8.5"]["lab"], CH["E9.5"]["lab"], np.array(panel),
               family_map=vemodel.FAMILY, rate=t1v6.RATE_CHALLENGE, seed=0)
print("fit", round(time.time() - t0), "s", flush=True)
share = fit.compose("lswot", h=1.0)
for lam in [float(x) for x in a.lams.split(",")]:
    Ce, me = fit.emit(share, lam=lam, h=1.0, n=5000, seed=a.seed)
    Cd = t1v6.depth_transform(Ce, a.kappa, np.random.default_rng(a.seed + 1000))
    X = data6.to_log(Cd)
    name = {1.0: "R1", 1.25: "R125", 1.5: "R15"}.get(lam, f"R{lam}")
    obs = pd.DataFrame(dict(celltype=pd.Categorical(CH["E9.5"]["lab"][me["donor"]]), state=me["state"], donor_state=me["donor_state"],
                            family=fit.st_fam[me["state"]], donor_cell=CH["E9.5"]["obs_names"][me["donor"]]))
    obs.index = [f"E10.5_v8r3_{i:06d}" for i in range(len(obs))]
    o = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), obs=obs, var=pd.DataFrame(index=pd.Index(panel)))
    o.uns["method"] = f"LS-WOT v6 rebuild, lambda {lam}, rate 1, kappa {a.kappa}, native means, seed {a.seed}"
    o.write_h5ad(os.path.join(a.out, f"{name}.h5ad"))
    reps.append(report(name, X, o.uns["method"], dict(lam=lam, kappa=a.kappa, seed=a.seed,
                       family_share=pd.Series(fit.st_fam[me["state"]]).value_counts(normalize=True).round(4).to_dict())))
json.dump(dict(candidates=reps, runtime_s=round(time.time() - t0)), open(os.path.join(a.out, "round3_report.json"), "w"), indent=1, default=str)
