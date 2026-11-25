"""Explore the harmonised E9.5 -> E14.5 (Feng 2022) rank-space shifts per E9.5 label; write out/v9/m1_lfc.npz and
out/v9/m1_explore.json (top genes per group, eligibility counts, cross-group structure)."""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp
import data6, late, late_data, model

t0 = time.time()
P = data6.PATHS
pf = model.preflight([P["E95"], P["genes"], P["feng2022"]])
CH = data6.load_challenge()
panel = list(CH["E9.5"]["genes"]); G = len(panel)
lab1 = CH["E9.5"]["lab"]; C1 = CH["E9.5"]["C"]
FC, flab, f2p, frep = late_data.load_feng_e145(panel, log=os.path.join(HERE, "out/v9/feng_subset_report.json"))
tech = late.technical_mask(panel)
out, L = {}, {}
for l1, lates in {**late.M1_COUNTERPART, **{k: v[1] for k, v in late.M3_STATES.items()}}.items():
    par = [l1] if l1 in late.M1_COUNTERPART else late.M3_STATES[l1][0]
    i1 = np.where(np.isin(lab1, par))[0]; iL = np.where(np.isin(flab, lates))[0]
    if len(i1) < 30 or len(iL) < 30:
        out[l1] = dict(skipped=True, n1=int(len(i1)), nL=int(len(iL))); continue
    lfc, info = late.harmonised_lfc(C1[i1], FC[iL], f2p, G, tech=tech)
    o = np.argsort(lfc)
    info["top_up"] = [(panel[i], round(float(lfc[i]), 2)) for i in o[::-1][:25]]
    info["top_down"] = [(panel[i], round(float(lfc[i]), 2)) for i in o[:25]]
    out[l1] = info; L[l1] = lfc
names = list(L)
M = np.vstack([L[n] for n in names])
nz = (np.abs(M) > 0).all(0)
cor = np.corrcoef(M[:, nz])
out["_cross_group_corr"] = dict(names=names, corr=np.round(cor, 3).tolist(), n_common_genes=int(nz.sum()))
out["_preflight"] = pf["verdict"]; out["_feng"] = frep; out["_runtime_s"] = round(time.time() - t0)
np.savez_compressed(os.path.join(HERE, "out/v9/m1_lfc.npz"), names=np.array(names), lfc=M.astype(np.float32))
json.dump(out, open(os.path.join(HERE, "out/v9/m1_explore.json"), "w"), indent=1, default=str)
for n in names:
    print(n, {k: out[n][k] for k in ("n_elig", "n1", "nL", "sd_lfc", "n_abs_gt_1", "rank_rho_mu")}, out[n]["top_up"][:8], out[n]["top_down"][:6])
