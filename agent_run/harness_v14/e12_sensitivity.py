"""E12.5 sensitivity table on the challenge data (fit once; E9.5 cells only are emitted; nothing written but stats).

    python e12_sensitivity.py --out out/E12_sensitivity.csv
Each row: one knob changed from the final E12.5 setting (lswot+prior beta 0.4, Feng endpoint w 0.5, lam 1,
kappa 1, native means c 0). Reports F2 statistics, forward slope, genes/cell and family shares.
"""
import os, sys, json, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd
import data6, t1v6, vemodel, model as M

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out/E12_sensitivity.csv"); a = ap.parse_args()
P = data6.PATHS
CH = data6.load_challenge(); panel = np.array([l.strip() for l in open(P["genes"]) if l.strip()])
fit = t1v6.Fit(CH["E8.5"]["C"], CH["E9.5"]["C"], CH["E8.5"]["lab"], CH["E9.5"]["lab"], panel,
               family_map=vemodel.FAMILY, rate=t1v6.RATE_CHALLENGE, seed=0)
pj = json.load(open(os.path.join(HERE, "lit", "prior_E12.5.json"))); pri = np.array([pj.get(f, 0.0) for f in fit.st_fam])
e_share, _ = M.endpoint_shares(P["feng2022"])
d01 = fit.delta01.copy(); d01[fit.sex] = 0.0
h = 3.0
def comp(k1, beta, ew):
    s = fit.compose("lswot" if k1 == "lswot+prior" else k1, h=h, prior_state=pri, beta=beta if k1 != "lswot" else 0.0)
    if ew > 0:
        s = M.apply_endpoint(s, fit.st_fam, e_share, ew, 3.0)[0]
    return s
FINAL = dict(k1="lswot+prior", beta=0.4, ew=0.5, lam=1.0, kappa=1.0, c=0.0)
VARS = [("final", {}), ("lam 0.5", dict(lam=0.5)), ("lam 0.75", dict(lam=0.75)), ("kappa 0.8", dict(kappa=0.8)),
        ("kappa 0.63", dict(kappa=0.63)), ("no endpoint (w 0)", dict(ew=0.0)), ("no priors (lswot only, w 0)", dict(k1="lswot", beta=0.0, ew=0.0)),
        ("beta 0.2", dict(beta=0.2)), ("hold composition", dict(k1="hold", beta=0.0, ew=0.0)), ("c +0.5", dict(c=0.5))]
rows = []
cache = {}
for lab, ch in VARS:
    k = {**FINAL, **ch}
    s = comp(k["k1"], k["beta"], k["ew"])
    key = (k["k1"], k["beta"], k["ew"], k["lam"])
    if key not in cache:
        cache[key] = fit.emit(s, lam=k["lam"], h=h, n=5000, seed=7)
    Ce, me = cache[key]
    Cd = t1v6.depth_transform(Ce, k["kappa"], np.random.default_rng(7 + 1000))
    X = data6.to_log(Cd)
    if k["c"] != 0:
        X, _ = t1v6.k3_correct(Cd, t1v6.pbm(X) + k["c"] * d01, tol=1e-4, newton=1, omega=1.8, max_iter=400)
    pb = t1v6.pbm(X); f = M.f2(pb, fit.pb1); dd = pb - fit.pb1
    fam = pd.Series(fit.st_fam[me["state"]]).value_counts(normalize=True)
    rows.append(dict(variant=lab, **k, F2_spearman=f["spearman_delta_pbref"], F2_n25=f["n_absdelta_ge_0p25"], F2_pass=f["passed"],
                     forward_slope=float(dd @ fit.delta01 / (fit.delta01 @ fit.delta01)), delta_sd=float(dd.std()),
                     genes_per_cell=float(np.diff(X.indptr).mean()),
                     **{f"share_{n}": round(float(v), 4) for n, v in fam.items()}))
    print(lab, rows[-1]["F2_spearman"], rows[-1]["F2_n25"], round(rows[-1]["forward_slope"], 3), flush=True)
pd.DataFrame(rows).fillna(0).to_csv(a.out, index=False)
