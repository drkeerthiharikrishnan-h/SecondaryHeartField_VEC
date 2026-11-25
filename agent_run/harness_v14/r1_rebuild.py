"""R1 rebuild (round3.py LS-WOT branch, lambda 1.0, kappa 0.63, seed 7). Board-scored 57.65 on T1:val (2026-10-04).
Expected sha256 of the written R1.h5ad: 0746105bf375f9cf12b6c3f30aa227e64eb0d7349e42a4f74546431488bf9c69"""
import os, sys, json, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd
import data6, t1v6, vemodel
out = sys.argv[1]; os.makedirs(out, exist_ok=True); t0 = time.time()
P = data6.PATHS; panel = [l.strip() for l in open(P["genes"]) if l.strip()]
CH = data6.load_challenge()
fit = t1v6.Fit(CH["E8.5"]["C"], CH["E9.5"]["C"], CH["E8.5"]["lab"], CH["E9.5"]["lab"], np.array(panel),
               family_map=vemodel.FAMILY, rate=t1v6.RATE_CHALLENGE, seed=0)
share = fit.compose("lswot", h=1.0)
lam, seed, kappa = 1.0, 7, 0.63
Ce, me = fit.emit(share, lam=lam, h=1.0, n=5000, seed=seed)
Cd = t1v6.depth_transform(Ce, kappa, np.random.default_rng(seed + 1000))
X = data6.to_log(Cd)
obs = pd.DataFrame(dict(celltype=pd.Categorical(CH["E9.5"]["lab"][me["donor"]]), state=me["state"], donor_state=me["donor_state"],
                        family=fit.st_fam[me["state"]], donor_cell=CH["E9.5"]["obs_names"][me["donor"]]))
obs.index = [f"E10.5_v8r3_{i:06d}" for i in range(len(obs))]
o = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), obs=obs, var=pd.DataFrame(index=pd.Index(panel)))
o.uns["method"] = f"LS-WOT v6 rebuild, lambda {lam}, rate 1, kappa {kappa}, native means, seed {seed}"
fp = os.path.join(out, "R1.h5ad"); o.write_h5ad(fp)
print(json.dumps(dict(sha256=hashlib.sha256(open(fp, "rb").read()).hexdigest(), runtime_s=round(time.time() - t0))))
