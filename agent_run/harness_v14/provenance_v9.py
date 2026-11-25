"""provenance_v9 -- contract 5.3 checks: every obs.donor_cell is a released E9.5 obs_name, no obsm, 5,000 cells, F2 gate."""
import os, sys, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, pandas as pd, anndata as ad, scipy.sparse as sp
from scipy.stats import spearmanr
import data6
E95 = ad.read_h5ad(data6.PATHS["E95"], backed="r"); names = set(E95.obs_names.astype(str))
C95, _ = data6.recover_counts(ad.read_h5ad(data6.PATHS["E95"]).X); pb95 = np.asarray(data6.to_log(C95).mean(0)).ravel(); e = pb95 > 0
out = []
for p in sys.argv[1:]:
    A = ad.read_h5ad(p); X = sp.csr_matrix(A.X); pb = np.asarray(X.mean(0)).ravel(); d = pb - pb95
    dc = A.obs["donor_cell"].astype(str).values
    rho = float(spearmanr(d[e], pb95[e]).correlation); n25 = int((np.abs(d) >= 0.25).sum())
    out.append(dict(file=os.path.basename(p), sha256=hashlib.sha256(open(p, "rb").read()).hexdigest(), n_cells=int(A.n_obs),
                    all_donors_are_E95_obs_names=bool(all(x in names for x in dc)), n_distinct_donors=int(len(set(dc))),
                    no_obsm=len(A.obsm.keys()) == 0, F2_spearman=round(rho, 4), F2_n25=n25, F2_pass=bool(abs(rho) < 0.3 and n25 >= 30),
                    emergent=(A.obs["emergent"].value_counts().to_dict() if "emergent" in A.obs else {})))
    out[-1]["contract_pass"] = bool(out[-1]["all_donors_are_E95_obs_names"] and out[-1]["no_obsm"] and out[-1]["n_cells"] == 5000 and out[-1]["F2_pass"])
json.dump(out, open(os.path.join(HERE, "out/v9/provenance_check_v9.json"), "w"), indent=1)
for r in out: print(r["file"], r["sha256"][:16], r["contract_pass"], r["F2_spearman"], r["F2_n25"], r["n_distinct_donors"])
